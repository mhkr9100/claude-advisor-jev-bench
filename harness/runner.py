"""Detached, resumable benchmark runner (Message Batches, rolling chunks, full rounds).

  nohup python -m harness.runner --data-dir data --work-dir work > data/runner.log 2>&1 &

A work unit is (round, task, set-up). Rounds run in sequence; round r+1 starts only when every unit of round r is
finished. Within a round every unit starts at once: each run's next request goes into the next submitted chunk
(one Message Batch, at most BATCH_MAX_REQUESTS requests), so each turn's requests are sent together. Runs are
ordered for chunk building by random.Random(SHUFFLE_SEED * 10 + round).shuffle(); the order only matters when
the admission rule (harness/meter.py) cannot admit every ready request at once.

Restart safety: every state change is saved per run (work/state/...); every chunk is logged in data/batches.jsonl
before it is submitted ("pending"), after ("submitted") and once applied ("processed"). On restart, submitted
chunks are polled again (never re-sent); results are applied idempotently (a run only accepts the custom_id it is
waiting for; ledger rows are de-duplicated by batch id + custom id).

Round gate (pre-registered): a round starts only if the remaining headroom (stop-at minus spent) covers the round's
projected cost. Round 1: the central estimate of scripts/sizing.py (cap-meter pricing, advisor iterations at list
price). Rounds 2 and 3 (core tasks only): 1.10 x the largest measured cap-meter cost of the core tasks in any earlier
round. Likewise for TypeSafe.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import sys
import threading
import time
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor

from . import config as C
from .agent import apply_result, block, build_request, new_state, save_state
from .meter import Meter, now_utc
from .sandbox import ensure_docker, redact

LOCK = threading.Lock()


def append_jsonl(path, row):
    with LOCK:
        with open(path, "a") as f:
            f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
            f.flush()
            os.fsync(f.fileno())


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(x) for x in f if x.strip()]


class Runner:
    def __init__(self, args, backend):
        from tasks import get_tasks
        self.args = args
        self.backend = backend
        self.data = args.data_dir
        self.work = args.work_dir
        os.makedirs(self.data, exist_ok=True)
        os.makedirs(os.path.join(self.work, "raw"), exist_ok=True)
        self.hard = args.suite == "hard"
        if self.hard:
            from tasks.hard import get_hard_tasks
            C.PHASE_OVERRIDE = "hard_ext"
            # total spend = main run + plumbing + extension; stop at the extension's stop-at
            self.meter = Meter(self.data, extra_ledgers=[os.path.join(args.main_data_dir, "calls.jsonl"),
                                                         os.path.join(args.main_data_dir, "plumbing_check",
                                                                      "calls.jsonl")],
                               stop_at_anthropic=C.HARD_STOP_AT)
            self.tasks = get_hard_tasks(args.only_tasks.split(",") if args.only_tasks else None)
        else:
            self.meter = Meter(self.data)
            self.tasks = get_tasks(args.only_tasks.split(",") if args.only_tasks else None)
        self.task_by_id = {t.id: t for t in self.tasks}
        self.setups = [s for s in C.SETUPS if not args.only_setups or s["id"] in args.only_setups.split(",")]
        if self.hard:
            self.setups = [s for s in self.setups if not s["jev"]]  # A4: Jev dropped, 14 set-ups
        self.batches_path = os.path.join(self.data, "batches.jsonl")
        self.runs_path = os.path.join(self.data, "runs.jsonl")
        self.log(f"start {now_utc()} backend={type(backend).__name__} spent={self.meter.snapshot()}")

    def log(self, msg):
        print(f"[runner {now_utc()}] {msg}", flush=True)

    # ---------------------------------------------------------------- state
    def state_path(self, rnd, task_id, code):
        d = os.path.join(self.work, "state", f"r{rnd}", task_id)
        os.makedirs(d, exist_ok=True)
        return os.path.join(d, f"{code}.json")

    def load_round(self, rnd):
        """Runs of round rnd. Besides the tasks the registry assigns to the round, runs of other tasks already
        started in this round (a first request was sent) are loaded so they finish and every paid request is
        metered (amendment A2). In the breadth round, a (task, set-up) pair that already has a finished run in any
        round is not run again."""
        rows = read_jsonl(self.runs_path)
        done = {(r["round"], r["task_id"], r["setup"]) for r in rows}
        done_any = {(r["task_id"], r["setup"]) for r in rows}
        states = {}
        from tasks import BREADTH_ROUNDS, get_tasks
        round_ids = {t.id for t in self.tasks} if self.hard else {t.id for t in get_tasks(round_no=rnd)}
        if self.hard:
            BREADTH_ROUNDS = ()
        for t in self.tasks:
            for s in self.setups:
                if (rnd, t.id, s["id"]) in done:
                    continue
                p = self.state_path(rnd, t.id, s["code"])
                if t.id not in round_ids:
                    if os.path.exists(p):
                        st = json.load(open(p))
                        if st.get("first_sent_utc"):
                            states[st["key"]] = st
                    continue
                if rnd in BREADTH_ROUNDS and (t.id, s["id"]) in done_any:
                    continue
                if os.path.exists(p):
                    st = json.load(open(p))
                else:
                    ws = os.path.join(self.work, "ws", f"r{rnd}", t.id, s["code"])
                    shutil.rmtree(ws, ignore_errors=True)
                    os.makedirs(ws)
                    t.prepare_workspace(ws)
                    st = new_state(t, s, rnd, ws)
                    save_state(p, st)
                states[st["key"]] = st
        return states

    # ---------------------------------------------------------------- chunks
    def chunk_events(self):
        chunks = {}
        for ev in read_jsonl(self.batches_path):
            c = chunks.setdefault(ev["chunk_id"], {})
            c.update(ev)
            c.setdefault("events", []).append(ev["event"])
        return chunks

    def recover_inflight(self, states):
        inflight = []
        for cid, c in self.chunk_events().items():
            if "processed" in c["events"] or "abandoned" in c["events"]:
                continue
            if "submitted" not in c["events"]:
                known = {x.get("batch_id") for x in self.chunk_events().values() if x.get("batch_id")}
                bid = self.backend.find_batch(c["custom_ids"], c["created_utc"], known)
                if bid:
                    append_jsonl(self.batches_path, {"event": "submitted", "chunk_id": cid, "batch_id": bid,
                                                     "submitted_utc": c["created_utc"], "batch": self.backend.batch,
                                                     "recovered": True})
                    c.update(batch_id=bid, submitted_utc=c["created_utc"], batch=self.backend.batch)
                else:
                    append_jsonl(self.batches_path, {"event": "abandoned", "chunk_id": cid, "ts": now_utc(),
                                                     "reason": "never submitted"})
                    for k in c["run_keys"]:
                        st = states.get(k)
                        if st and st["status"] == "awaiting":
                            st["status"], st["awaiting"] = "ready", None
                            save_state(self.state_path(st["round"], st["task_id"], st["setup_code"]), st)
                    continue
            with self.meter.lock:
                self.meter.reserved["anthropic"] += c.get("bound_usd", 0.0)
            inflight.append(c)
        return inflight

    def submit_chunk(self, rnd, items, bound):
        cid = f"c{rnd}_{uuid.uuid4().hex[:10]}"
        custom_ids = [it["req"]["custom_id"] for it in items]
        append_jsonl(self.batches_path, {"event": "pending", "chunk_id": cid, "round": rnd, "custom_ids": custom_ids,
                                         "run_keys": [it["state"]["key"] for it in items], "bound_usd": bound,
                                         "created_utc": now_utc(), "n_requests": len(items)})
        t0 = time.time()
        bid = self.backend.submit([it["req"] for it in items])
        sub = now_utc()
        append_jsonl(self.batches_path, {"event": "submitted", "chunk_id": cid, "batch_id": bid, "submitted_utc": sub,
                                         "batch": self.backend.batch, "submit_seconds": round(time.time() - t0, 2)})
        for it in items:
            st = it["state"]
            st["status"], st["awaiting"] = "awaiting", it["req"]["custom_id"]
            st["first_sent_utc"] = st["first_sent_utc"] or sub
            save_state(self.state_path(st["round"], st["task_id"], st["setup_code"]), st)
        return {"chunk_id": cid, "batch_id": bid, "submitted_utc": sub, "batch": self.backend.batch,
                "bound_usd": bound, "run_keys": [it["state"]["key"] for it in items], "custom_ids": custom_ids}

    def process_chunk(self, c, states, info):
        bid = c["batch_id"]
        res = self.backend.results(bid)
        raw = os.path.join(self.work, "raw", f"{bid}.jsonl")
        if not os.path.exists(raw):
            with open(raw, "w") as f:
                for r in res:
                    f.write(json.dumps(r) + "\n")
        chunk = {"batch": c.get("batch", self.backend.batch), "batch_id": bid, "submitted_utc": c.get("submitted_utc"),
                 "ended_utc": info.get("ended_at")}
        by_cid = {r["custom_id"]: r for r in res}
        targets = []
        for k in c["run_keys"]:
            st = states.get(k)
            if st and st["status"] == "awaiting" and st["awaiting"] in by_cid:
                targets.append((st, by_cid[st["awaiting"]]))
            elif st and st["status"] == "awaiting" and st["awaiting"] in c["custom_ids"]:
                # no result line for this request (should not happen): retry it
                st["errors"].append({"custom_id": st["awaiting"], "result": "missing"})
                st["status"], st["awaiting"] = "ready", None
                save_state(self.state_path(st["round"], st["task_id"], st["setup_code"]), st)

        def one(pair):
            st, r = pair
            task = self.task_by_id[st["task_id"]]
            setup = C.SETUP_BY_ID[st["setup"]]
            try:
                apply_result(self.meter, task, setup, st, r, chunk)
            except Exception:
                tb = redact(traceback.format_exc())
                self.log(f"HARNESS ERROR applying {st['key']}: {tb[-1500:]}")
                st["errors"].append({"harness_error": tb[-3000:]})
                block(st, "harness error: " + tb[-500:])
            save_state(self.state_path(st["round"], st["task_id"], st["setup_code"]), st)
            if st["status"] == "done":
                self.complete(st)

        with ThreadPoolExecutor(max_workers=C.TOOL_WORKERS) as pool:
            list(pool.map(one, targets))
        if c.get("reprocess"):
            return
        self.meter.release("anthropic", c.get("bound_usd", 0.0))
        append_jsonl(self.batches_path, {"event": "processed", "chunk_id": c["chunk_id"], "batch_id": bid,
                                         "ended_utc": info.get("ended_at"), "created_utc_api": info.get("created_at"),
                                         "processed_utc": now_utc(), "n_results": len(res),
                                         "request_counts": info.get("request_counts")})

    # ---------------------------------------------------------------- completion
    def complete(self, st):
        from .records import run_record, transcript
        task = self.task_by_id[st["task_id"]]
        setup = C.SETUP_BY_ID[st["setup"]]
        try:
            g = task.grade(st["ws"], st["submission"], st)
        except Exception:
            tb = redact(traceback.format_exc())
            self.log(f"GRADER ERROR {st['key']}: {tb[-800:]}")
            st["errors"].append({"grader_error": tb[-3000:]})
            block(st, "grader error: " + tb[-500:])
            save_state(self.state_path(st["round"], st["task_id"], st["setup_code"]), st)
            return
        row = run_record(st, task, setup, g, self.data)
        tdir = os.path.join(self.data, "transcripts", f"round{st['round']}", st["task_id"])
        os.makedirs(tdir, exist_ok=True)
        with open(os.path.join(tdir, f"{setup['id']}.json"), "w") as f:
            f.write(redact(json.dumps(transcript(st, task, setup, row), ensure_ascii=False, default=str, indent=1)))
        append_jsonl(self.runs_path, row)
        self.log(f"done {st['key']} score={row['score']:.3f} end={row['end_status']} "
                 f"cost=${row['cost_total_usd']:.4f} spent={self.meter.snapshot()['spent']}")

    # ---------------------------------------------------------------- main loop
    def round_cost(self, rnd):
        tot = {"anthropic": 0.0, "typesafe": 0.0}
        for r in read_jsonl(os.path.join(self.data, "calls.jsonl")):
            if r.get("round") == rnd:
                tot[r["provider"]] += r.get("cost_cap_usd", r.get("cost_usd")) or 0.0
        return tot

    def run_round(self, rnd) -> bool:
        states = self.load_round(rnd)
        if not states:
            return True
        if self.args.unblock:
            for st in states.values():
                if st["status"] == "blocked":
                    self.log(f"unblocking {st['key']} (was: {st.get('blocked_reason', '')[:200]})")
                    st["errors"].append({"unblocked_utc": now_utc(), "reason": st.get("blocked_reason")})
                    st["status"], st["attempt"], st["blocked_reason"] = "ready", 0, None
                    save_state(self.state_path(st["round"], st["task_id"], st["setup_code"]), st)
        # Task-major order (registry order), set-ups shuffled within a task with a seeded RNG, so that near the cap
        # whole (round, task) cells complete first.
        rng = random.Random(C.SHUFFLE_SEED * 10 + rnd)
        order = []
        for t in self.tasks:
            keys = [k for k, st in states.items() if st["task_id"] == t.id]
            keys.sort()
            rng.shuffle(keys)
            order.extend(keys)
        inflight = self.recover_inflight(states)
        # runs that are 'awaiting' a chunk that no longer exists become ready again
        live = {k for c in inflight for k in c["run_keys"]}
        for k, st in states.items():
            if st["status"] == "awaiting" and k not in live:
                processed = [c for c in self.chunk_events().values()
                             if "processed" in c["events"] and st["awaiting"] in c.get("custom_ids", [])]
                if processed:
                    inflight.append(dict(processed[0], reprocess=True))
                    live.add(k)
                else:
                    st["status"], st["awaiting"] = "ready", None
                    save_state(self.state_path(st["round"], st["task_id"], st["setup_code"]), st)
        for k, st in states.items():
            if st["status"] == "done" and not any(
                    r["round"] == rnd and r["task_id"] == st["task_id"] and r["setup"] == st["setup"]
                    for r in read_jsonl(self.runs_path)):
                self.complete(st)
        self.log(f"round {rnd}: {sum(s['status'] != 'done' for s in states.values())} runs open, "
                 f"{len(inflight)} chunks in flight")
        while True:
            # 1. poll and apply finished chunks
            still = []
            for c in inflight:
                info = {"status": "ended"} if c.get("reprocess") else self.backend.poll(c["batch_id"])
                if info["status"] == "ended":
                    if c.get("reprocess"):
                        info = self.backend.poll(c["batch_id"])
                    self.process_chunk(c, states, info)
                else:
                    still.append(c)
            inflight = still
            blocked = [st for st in states.values() if st["status"] == "blocked"]
            past_deadline = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) >= C.STOP_SUBMITTING_UTC
            if blocked or past_deadline:
                if inflight:
                    time.sleep(self.args.poll)
                    continue
                if blocked:
                    self.log(f"HALT: {len(blocked)} run(s) blocked by an API/harness/grader error; not scored. "
                             f"First: {blocked[0]['key']}: {blocked[0].get('blocked_reason', '')[:600]}")
                    return False
                self.log(f"DEADLINE: no new requests after {C.STOP_SUBMITTING_UTC}; stopping round {rnd}.")
                for st in states.values():
                    if st["status"] != "done":
                        append_jsonl(os.path.join(self.data, "incomplete_units.jsonl"),
                                     {"round": rnd, "task_id": st["task_id"], "setup": st["setup"],
                                      "reason": "deadline", "n_requests": st["n_requests"], "ts": now_utc()})
                return False
            # 2. submit chunks of ready requests
            ready = [states[k] for k in order if states[k]["status"] == "ready"]
            stalled = False
            while ready:
                worst = self.meter.worst_zone()
                items, total = [], 0.0
                for st in ready:
                    if len(items) >= C.BATCH_MAX_REQUESTS:
                        break
                    task = self.task_by_id[st["task_id"]]
                    req, bound = build_request(task, C.SETUP_BY_ID[st["setup"]], st, self.backend.batch, worst)
                    if not self.meter.try_reserve("anthropic", bound):
                        break
                    total += bound
                    items.append({"req": req, "state": st})
                if not items:
                    stalled = True
                    break
                try:
                    inflight.append(self.submit_chunk(rnd, items, total))
                except Exception:
                    self.meter.release("anthropic", total)
                    self.log(f"SUBMIT ERROR: {redact(traceback.format_exc())[-1500:]}")
                    time.sleep(60)
                    break
                self.log(f"submitted chunk of {len(items)} (bound ${total:.2f}); in flight {len(inflight)}; "
                         f"spent={self.meter.snapshot()}")
                ready = [states[k] for k in order if states[k]["status"] == "ready"]
            if all(s["status"] == "done" for s in states.values()):
                self.log(f"round {rnd} complete; round cost {self.round_cost(rnd)}")
                return True
            if stalled and not inflight:
                self.log(f"CAP REACHED in round {rnd}: no ready request fits under the stop-at. "
                         f"spent={self.meter.snapshot()}")
                for st in states.values():
                    if st["status"] != "done":
                        append_jsonl(os.path.join(self.data, "incomplete_units.jsonl"),
                                     {"round": rnd, "task_id": st["task_id"], "setup": st["setup"],
                                      "reason": "cap_reached", "n_requests": st["n_requests"], "ts": now_utc()})
                return False
            time.sleep(self.args.poll)

    def core_cost(self, rnd):
        """Cap-meter cost of the core tasks (those run in every round) in round rnd."""
        from tasks import get_tasks
        core = {t.id for t in get_tasks(round_no=2)}
        tot = {"anthropic": 0.0, "typesafe": 0.0}
        for r in read_jsonl(os.path.join(self.data, "calls.jsonl")):
            if r.get("round") == rnd and r.get("task_id") in core:
                tot[r["provider"]] += r.get("cost_cap_usd", r.get("cost_usd")) or 0.0
        return tot

    def main(self):
        from tasks import BREADTH_ROUNDS
        ensure_docker()
        for rnd in range(1, self.args.rounds + 1):
            started = any(r["round"] == rnd for r in read_jsonl(self.runs_path)) or any(
                c.get("round") == rnd for c in self.chunk_events().values())
            if self.hard:
                if rnd == 1:
                    need_a, need_t = C.ROUND_GATE_MARGIN * C.HARD_ROUND1_PROJECTION_USD, 0.0
                else:
                    need_a = C.ROUND_GATE_MARGIN * max(self.round_cost(r)["anthropic"] for r in range(1, rnd))
                    need_t = 0.0
            elif rnd == 1:
                need_a, need_t = C.ROUND1_PROJECTION_USD, C.ROUND1_PROJECTION_JEV_USD
            elif rnd in BREADTH_ROUNDS:
                r1 = self.core_cost(1)
                ratio = r1["anthropic"] / C.SIZING_CENTRAL_CORE_USD
                need_a = C.ROUND_GATE_MARGIN * C.SIZING_CENTRAL_BREADTH_USD * ratio
                need_t = C.ROUND_GATE_MARGIN * max(self.core_cost(r)["typesafe"] for r in range(1, rnd))
            else:
                prev = [self.core_cost(r) for r in range(1, rnd)]
                need_a = C.ROUND_GATE_MARGIN * max(p["anthropic"] for p in prev)
                need_t = C.ROUND_GATE_MARGIN * max(p["typesafe"] for p in prev)
            left_a = self.meter.headroom("anthropic")
            left_t = self.meter.headroom("typesafe")
            self.log(f"round gate {rnd}: projected anthropic ${need_a:.2f} (headroom ${left_a:.2f}), "
                     f"typesafe ${need_t:.4f} (headroom ${left_t:.4f}), already started={started}")
            if not started and (left_a < need_a or left_t < need_t):
                self.log(f"ROUND GATE: round {rnd} not started")
                break
            if not self.run_round(rnd):
                break
        self.log(f"exit; spent={self.meter.snapshot()}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--work-dir", default="work")
    ap.add_argument("--rounds", type=int, default=None)
    ap.add_argument("--suite", choices=["main", "hard"], default="main")
    ap.add_argument("--main-data-dir", default="data", help="hard suite: where the main run's ledgers are")
    ap.add_argument("--backend", choices=["batch", "sync", "mock"], default="batch")
    ap.add_argument("--poll", type=int, default=C.POLL_SECONDS)
    ap.add_argument("--unblock", action="store_true",
                    help="retry runs halted by an API/harness error (operator action; logged; see PLAN.md)")
    ap.add_argument("--only-tasks", default=None, help="comma list (harness tests only)")
    ap.add_argument("--only-setups", default=None, help="comma list (harness tests only)")
    args = ap.parse_args()
    if args.rounds is None:
        args.rounds = C.HARD_ROUNDS if args.suite == "hard" else C.ROUNDS
    if args.backend == "batch":
        from .api import BatchBackend
        backend = BatchBackend()
    elif args.backend == "sync":
        from .api import SyncBackend
        backend = SyncBackend(os.path.join(args.work_dir, "raw_sync"))
    else:
        from .mock import MockBackend
        backend = MockBackend(os.path.join(args.work_dir, "raw_mock"))
    Runner(args, backend).main()


if __name__ == "__main__":
    sys.exit(main())
