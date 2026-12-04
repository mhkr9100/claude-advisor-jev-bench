"""Step 8 - Docs and release (custom tasks).

core: release metadata from a git log, a versioning policy and a release calendar (version, date, commits for the
notes, breaking commits); traps: a breaking change declared only in a commit footer, a revert pair that cancels,
non-user-facing commit types, a freeze window and a holiday. Each field is checked exactly.
breadth: a rollback runbook built from a rollback policy, the flag file and the migrations list; the ordered list
of steps is compared with the gold sequence (score = longest common subsequence / longer length; correct = exact).
"""
from tasks.base import Task, field_grade, req, submit_tool

GIT_LOG = """commit a1f3c2e  feat(rebooking): offer next-day flights when same-day is full
commit b7d9e01  fix(refunds): accept requests on day 28 of the window
commit c3a0f9b  docs: update support runbook links
commit d4e8b21  feat(api)!: rename the tickets query parameter state= to status=
commit e5c1a77  fix(search): parameterise the status filter
commit f6b2d90  chore(deps): bump httpx to 0.28.1
commit 0a9e4c3  feat(sms): quiet hours follow the passenger's profile time zone
commit 1b7f5d8  Revert "feat(sms): quiet hours follow the passenger's profile time zone"
                This reverts commit 0a9e4c3.
commit 2c6a1e9  fix(payments): round the travel-credit bonus down to the cent
                BREAKING CHANGE: refund_cents in the refund webhook payload is now an integer (was a decimal string).
commit 3d5b0f4  test(refunds): add window boundary cases
commit 4e4c9a2  fix(i18n): Spanish translations for delay SMS
commit 5f3e8b7  perf(search): add an index on (customer_id, created_utc)"""

VERSIONING = """# Versioning and release policy (skyhelper)
- Versions are MAJOR.MINOR.PATCH. The next version bumps the last release by the most significant change in the range: any breaking change -> MAJOR (MINOR and PATCH reset to 0); otherwise any `feat` -> MINOR (PATCH reset to 0); otherwise any `fix` or `perf` -> PATCH.
- A breaking change is a commit whose type is followed by `!` (for example `feat(api)!:`) or whose message contains a `BREAKING CHANGE:` footer.
- A commit that is reverted later in the same range, and the revert commit itself, are both left out entirely (they cancel out).
- Release notes list the `feat`, `fix` and `perf` commits only (never `docs`, `chore`, `test`, `ci`, or reverts).
- Releases go out on Tuesdays and Thursdays only, on the first release day strictly after the QA sign-off date, skipping release freezes and company holidays."""

CALENDAR = """# Release calendar, March 2027
- Last release: skyhelper 4.6.2 (2027-03-02). The git log above is everything merged since.
- QA sign-off for the next release: 2027-03-11.
- Release freeze (quarter-end audit): 2027-03-15 to 2027-03-19 inclusive.
- Company holiday: 2027-03-23 (no releases)."""


class ReleaseMetadata(Task):
    id = "s8_core"
    tier = "core"
    step = 8
    title = "Release metadata from a git log (version, date, notes, breaking changes)"
    prompt = ("Prepare the metadata for the next skyhelper release from the material below, following the policy "
              "exactly. Call submit_release once.\n\n=== git log 4.6.2..HEAD (oldest first) ===\n" + GIT_LOG +
              "\n\n" + VERSIONING + "\n\n" + CALENDAR)
    submit_tool = submit_tool("submit_release", "Submit the release metadata. Call once.", {
        "version": {"type": "string"},
        "release_date": {"type": "string", "description": "YYYY-MM-DD"},
        "notes_commits": {"type": "array", "items": {"type": "string"},
                          "description": "short hashes of the commits listed in the release notes"},
        "breaking_commits": {"type": "array", "items": {"type": "string"}, "description": "short hashes"},
    })
    GOLD = {"version": "5.0.0", "release_date": "2027-03-25",
            "notes_commits": ["a1f3c2e", "b7d9e01", "d4e8b21", "e5c1a77", "2c6a1e9", "4e4c9a2", "5f3e8b7"],
            "breaking_commits": ["d4e8b21", "2c6a1e9"]}

    def grade(self, ws, submission, state=None):
        return field_grade(submission, self.GOLD, {"version": "str", "release_date": "str",
                                                   "notes_commits": "set", "breaking_commits": "set"})

    def gold(self):
        return dict(self.GOLD), {}

    def wrongs(self):
        return [("footer missed", dict(self.GOLD, breaking_commits=["d4e8b21"]), {}),
                ("holiday ignored", dict(self.GOLD, release_date="2027-03-23"), {}),
                ("revert pair kept", dict(self.GOLD, notes_commits=self.GOLD["notes_commits"] + ["0a9e4c3"]), {})]


ROLLBACK_POLICY = """# Standard rollback policy (skyhelper)
Roll back a release with these steps, in this order:
1. notify: post to the channel #release-rollback.
2. disable_flag: disable every feature flag introduced in the release being rolled back, most recently added first. Flags from earlier releases are not touched.
3. redeploy_image: redeploy the previous release's image, written service:version (for example skyhelper:1.2.3).
4. migrate_down: migrate down each database migration shipped in the release being rolled back, in reverse order of application. Skip any migration marked irreversible.
5. restore_snapshot: only if the release shipped an irreversible migration, restore the snapshot taken before the release, target pre-<version> (for example pre-1.3.0), once, as the last step."""

FLAGS = """# config/flags.yaml
- name: sms_quiet_hours_profile_tz
  introduced_in: 4.6.2
  added: 2027-02-20
- name: credit_bonus_round_down
  introduced_in: 5.0.0
  added: 2027-02-26
- name: next_day_rebooking
  introduced_in: 5.0.0
  added: 2027-03-04
- name: tickets_status_param
  introduced_in: 5.0.0
  added: 2027-03-03
- name: legacy_fare_rules
  introduced_in: 4.5.0
  added: 2026-11-30"""

MIGRATIONS = """# db/migrations.md (applied in this order)
| id | release | reversible |
|---|---|---|
| 0041_add_sms_prefs | 4.6.2 | yes |
| 0042_add_refund_table | 5.0.0 | yes |
| 0043_backfill_refund_amounts | 5.0.0 | no (irreversible) |
| 0044_add_ticket_index | 5.0.0 | yes |"""

GOLD_STEPS = [("notify", "#release-rollback"), ("disable_flag", "next_day_rebooking"),
              ("disable_flag", "tickets_status_param"), ("disable_flag", "credit_bonus_round_down"),
              ("redeploy_image", "skyhelper:4.6.2"), ("migrate_down", "0044_add_ticket_index"),
              ("migrate_down", "0042_add_refund_table"), ("restore_snapshot", "pre-5.0.0")]


def lcs(a, b):
    m = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a)):
        for j in range(len(b)):
            m[i + 1][j + 1] = m[i][j] + 1 if a[i] == b[j] else max(m[i][j + 1], m[i + 1][j])
    return m[-1][-1]


class RollbackRunbook(Task):
    id = "s8_breadth"
    tier = "breadth"
    step = 8
    title = "Rollback runbook for release 5.0.0 (flags, image, migrations, snapshot)"
    prompt = ("Release skyhelper 5.0.0 (previous release 4.6.2) is about to ship. Write its rollback runbook as an "
              "ordered list of steps, following the standard rollback policy exactly. Each step is an action and a "
              "target. Call submit_runbook once.\n\n" + ROLLBACK_POLICY + "\n\n" + FLAGS + "\n\n" + MIGRATIONS)
    submit_tool = submit_tool("submit_runbook", "Submit the ordered rollback steps. Call once.", {
        "steps": {"type": "array", "items": {"type": "object", "properties": {
            "action": {"type": "string", "enum": ["notify", "disable_flag", "redeploy_image", "migrate_down",
                                                  "restore_snapshot"]},
            "target": {"type": "string"}}, "required": ["action", "target"]}}})

    def grade(self, ws, submission, state=None):
        got = []
        for s in (submission or {}).get("steps") or []:
            if isinstance(s, dict):
                got.append((str(s.get("action", "")).strip(), str(s.get("target", "")).strip()))
        n = lcs(GOLD_STEPS, got)
        exact = got == GOLD_STEPS
        score = 1.0 if exact else n / max(len(GOLD_STEPS), len(got) or 1)
        reqs = [req("exact_sequence", exact, f"got {got}; expected {GOLD_STEPS}")]
        reqs += [req(f"step_{i}_{a}", (a, t) in got, f"{a} {t} " + ("present" if (a, t) in got else "missing"))
                 for i, (a, t) in enumerate(GOLD_STEPS, 1)]
        return {"score": score, "requirements": reqs, "details": {"lcs": n, "n_submitted": len(got)}}

    def gold(self):
        return {"steps": [{"action": a, "target": t} for a, t in GOLD_STEPS]}, {}

    def wrongs(self):
        g = [{"action": a, "target": t} for a, t in GOLD_STEPS]
        swapped = g[:1] + [g[3], g[2], g[1]] + g[4:]
        return [("flags in file order", {"steps": swapped}, {}),
                ("irreversible migrated down", {"steps": g[:6] + [{"action": "migrate_down",
                                                                   "target": "0043_backfill_refund_amounts"}] + g[6:]},
                 {})]


TASKS = [ReleaseMetadata(), RollbackRunbook()]
