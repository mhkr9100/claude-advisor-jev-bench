"""Request back-ends behind one interface: the Message Batches API (default), synchronous Messages calls
(fallback, standard prices) and an offline mock (harness tests only; its output is never published).

Interface:
  submit(requests) -> batch_id        requests = [{"custom_id": str, "params": dict}]
  poll(batch_id) -> dict              {"status": "in_progress"|"ended", ...timing}
  results(batch_id) -> list[dict]     raw result lines: {"custom_id", "result": {"type", "message"|"error"}}
"""
from __future__ import annotations

import json
import os
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import anthropic

from . import config as C
from .sandbox import redact

_client = None


def client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        # The key is passed explicitly: the SDK would otherwise look for ANTHROPIC_API_KEY, which is not used here.
        _client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_llm_ADVISOR_JEV_TESTING"], max_retries=4,
                                      timeout=600.0)
    return _client


BETAS = [C.ADVISOR_BETA]  # sent on every batch (harmless for requests without the advisor tool)


class BatchBackend:
    batch = True

    def submit(self, requests: list[dict]) -> str:
        b = client().beta.messages.batches.create(requests=requests, betas=BETAS)
        return b.id

    def poll(self, batch_id: str) -> dict:
        b = client().beta.messages.batches.retrieve(batch_id, betas=BETAS)
        st = "ended" if b.processing_status == "ended" else "in_progress"
        return {"status": st, "created_at": str(b.created_at), "ended_at": str(b.ended_at) if b.ended_at else None,
                "request_counts": b.request_counts.model_dump(mode="json")}

    def results(self, batch_id: str) -> list[dict]:
        raw = client().beta.messages.batches.with_raw_response.results(batch_id, betas=BETAS)
        text = raw.http_response.read().decode("utf-8")
        return [json.loads(line) for line in text.splitlines() if line.strip()]

    def find_batch(self, custom_ids: list[str], created_after: str, known: set | None = None) -> str | None:
        """Recover a batch whose id was not recorded (crash between create and record)."""
        from datetime import datetime, timedelta, timezone
        n = len(custom_ids)
        after = datetime.strptime(created_after, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) - timedelta(
            minutes=2)
        hits = [b.id for b in client().beta.messages.batches.list(limit=50, betas=BETAS)
                if b.id not in (known or set()) and b.created_at >= after
                and sum(b.request_counts.model_dump().values()) == n]
        return hits[0] if len(hits) == 1 else None


class SyncBackend:
    """Standard-price fallback: every request is sent at once as a streamed Messages call."""
    batch = False

    def __init__(self, raw_dir: str, workers: int = 8):
        self.workers = workers
        self.raw_dir = raw_dir
        os.makedirs(raw_dir, exist_ok=True)

    def _one(self, req: dict) -> dict:
        p = dict(req["params"])
        t0 = time.time()
        try:
            with client().beta.messages.stream(betas=BETAS, **p) as s:
                msg = s.get_final_message()
            out = {"custom_id": req["custom_id"], "result": {"type": "succeeded",
                                                              "message": msg.model_dump(mode="json", exclude_none=True)}}
        except anthropic.APIStatusError as e:
            body = getattr(e, "body", None) or {}
            err = (body.get("error") if isinstance(body, dict) else None) or {"type": type(e).__name__,
                                                                               "message": redact(str(e))[:800]}
            out = {"custom_id": req["custom_id"], "result": {"type": "errored", "error": {"type": "error", "error": err}}}
        except anthropic.APIConnectionError as e:
            out = {"custom_id": req["custom_id"], "result": {"type": "errored", "error": {
                "type": "error", "error": {"type": "api_error", "message": redact(str(e))[:800]}}}}
        out["_latency_s"] = round(time.time() - t0, 3)
        return out

    def submit(self, requests: list[dict]) -> str:
        bid = "sync_" + uuid.uuid4().hex[:16]
        start = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            res = list(pool.map(self._one, requests))
        end = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with open(os.path.join(self.raw_dir, bid + ".jsonl"), "w") as f:
            for r in res:
                f.write(json.dumps(dict(r, _created_at=start, _ended_at=end)) + "\n")
        return bid

    def poll(self, batch_id: str) -> dict:
        rows = self.results(batch_id)
        return {"status": "ended", "created_at": rows[0].get("_created_at") if rows else None,
                "ended_at": rows[0].get("_ended_at") if rows else None}

    def results(self, batch_id: str) -> list[dict]:
        with open(os.path.join(self.raw_dir, batch_id + ".jsonl")) as f:
            return [json.loads(x) for x in f if x.strip()]

    def find_batch(self, custom_ids, created_after, known=None):
        return None
