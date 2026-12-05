#!/usr/bin/env python3
"""
day_trader_pro/tests/test_panel_mirror.py — v1.5

v1.5  2026-12-05  r599 / WAKE.1 — selector.py, config.ALWAYS_ON and MAX_DISCRETIONARY are deleted (the operator,
      2026-12-04: "No floor. No discretionary. Every tagged instance wakes & trades."). C1 drops the
      UNIVERSE == selector.PANEL row (the module is gone; s3_sweep.PANEL is UNIVERSE, pinned there); C2 now
      pins that the floor and the discretionary bound are GONE from config. C3-C7 unchanged.
v1.4  2026-11-27  r593 / FLEETCUT.1 — 15 -> 9. NVDA, AMD, META, CRM and AVGO retired by the
      operator 2026-11-27 ("I see no further benefit to starting those boxes"; he
      terminates the instances) and AAL dropped (no box in the instance map). All six
      join TERMINATED and RETIRED_KEPT. C1 now pins the nine BY NAME, not only a count.
      C5 also pins the ALWAYS_KEEP literal itself (its _engine_boxes path swallows an
      import failure). NEW C6: the history lists keep every retired box (MAIN_BOXES,
      TEST_BOXES, OTV5_SINCE; box_lineage still resolves NVDA's 11-20 rows to OTV5).
      NEW C7: config.RETIRED_BOXES names every retired box and none of them is listed.

v1.3  2026-10-03  r457 / OPS.64 — C3/C4 SIMULATE THE INSTANCE MAP. _missing()
      reads the map since r457; the fixture now hands it a map equal to the
      list, so these checks test _missing's rule and make no AWS call. The
      lists are the printed FALLBACK now — retiring a box needs no edit here.

v1.2  2026-09-29  r455 / OPS.62 — 17 -> 15. MU and PLTR retired by operator ruling (feed
      integrity: the two worst performers), instances TERMINATED 09-29. They
      join TERMINATED, so C1 and C3 now pin that neither is listed or woken.
      C5 NEW: their S3 HISTORY IS KEPT. Unlike the 08-20 cull, these trades
      came from the CURRENT engine and belong to the R record the Saturday
      brief reads, so s3_sweep must refuse them even though they left the
      panel. strategy_registry.MAIN_BOXES keeps them for the same reason.

v1.1  2026-09-24  r423 / OPS.47 — 15 -> 17. AAL and SOFI join the REPORTING
      universe. This gate's subject is unchanged and deliberately so: it pins
      that the three repositories agree on the list, not that the list gates
      anything. Since r423 the WAKE is discovered by tag and does not consult
      this list at all — see tests/check_fleet_discovery.py F4.

One fleet, named in three repositories. This pins them together.

v1.0  2026-08-20  Written with config v0.1.5 (UNIVERSE pruned 29 -> 15).

WHY. `config.UNIVERSE`, `selector.PANEL` and `market_brief_v1/config.py::PANEL`
all name the same fifteen boxes. Whichever gets updated becomes the truth and
the others rot — the failure this project keeps finding in its own code. A
comment saying "keep these in sync" is not a mechanism.

⚠️ THE SECOND HALF IS THE ONE THAT MATTERS, AND IT EXECUTES.
`eod_backfill._missing()` iterates config.UNIVERSE and returns every symbol with
no OHLC csv for the date. While UNIVERSE carried the 14 terminated boxes, that
function reported them short EVERY NIGHT and handed them to the sat-out wake —
the exact phase the fleet resize was meant to retire. C3 drives the real
function against an empty tape directory and asserts no terminated name comes
back. A list-equality check alone would not have proven the wake is gone.

⚠️ AND IT ASSERTS THE PHASE'S REAL JOB SURVIVES. Pruning must not turn
_missing() into a function that can never report anything: a PANEL box whose
harvest genuinely failed still has to surface. C4 pins that.

BORN RED, verified 2026-08-20 against pristine HEAD a50a104:
  C1 -> "UNIVERSE has 29 names, expected 15"
  C3 -> "_missing() returned terminated boxes: AAPL, COST, DIA, ..."

Run:  cd ~/day_trader_pro && python3 tests/test_panel_mirror.py
"""

from __future__ import annotations

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config          # noqa: E402

# Terminated 2026-08-20. Not "deprioritised" — the instances are gone from EC2.
TERMINATED = ["AAPL", "COST", "DIA", "GLD", "GS", "IWM", "JPM", "LLY",
              "MSFT", "ORCL", "SMCI", "SMH", "TLT", "XOM",
              "MU", "PLTR",          # v1.2 — retired 2026-09-29, history KEPT
              "NVDA", "AMD", "META", "CRM", "AVGO", "AAL"]   # v1.4 — retired 2026-11-27, history KEPT
RETIRED_KEPT = ["MU", "PLTR", "NVDA", "AMD", "META", "CRM", "AVGO", "AAL"]   # terminated, their S3 history stays
# v1.4 — the live fleet, by name (the operator, 2026-11-27).
NINE = ["SPX", "QQQ", "TSLA", "AMZN", "GOOGL", "NFLX", "UNH", "CVX", "SOFI"]

PROBLEMS: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  - {detail}" if (detail and not ok) else ""))
    if not ok:
        PROBLEMS.append(name)


def main() -> int:
    print("=" * 68)
    print("PANEL MIRROR: one fleet, three repos, and no ghost wakes")
    print("=" * 68)

    uni = list(config.UNIVERSE)
    import s3_sweep as _sw
    panel = sorted(_sw.PANEL)

    # ── C1/C2 the mirror ─────────────────────────────────────────────────
    # v1.2 — 15: MU and PLTR retired 2026-09-29.
    # r423 — 17: AAL and SOFI joined the REPORTING universe. The wake no
    # longer reads this list at all (it discovers by tag), so this number is
    # now about the brief's coverage and nothing else.
    check("C1 UNIVERSE size", len(uni) == 9,
          f"UNIVERSE has {len(uni)} names, expected 9")
    check("C1 UNIVERSE is the nine", sorted(uni) == sorted(NINE) and len(set(uni)) == len(uni),
          f"UNIVERSE={sorted(uni)} expected {sorted(NINE)}")
    check("C1 UNIVERSE == s3_sweep.PANEL", set(uni) == set(panel),
          f"only in UNIVERSE={sorted(set(uni) - set(panel))} "
          f"only in PANEL={sorted(set(panel) - set(uni))}")
    ghosts = sorted(set(TERMINATED) & set(uni))
    check("C1 no terminated box in UNIVERSE", not ghosts, f"still listed: {ghosts}")
    # v1.5 (r599) — no floor and no discretionary bound: the tag is the roster.
    left = [n for n in ("ALWAYS_ON", "MAX_DISCRETIONARY", "MODEL", "MODEL_MAX_TOKENS") if hasattr(config, n)]
    check("C2 config carries no wake floor and no discretionary bound", not left,
          f"still defined: {left}")

    # ── C3/C4 the sat-out wake, driven for real ──────────────────────────
    import eod_backfill
    import instance_registry as _ir

    # r457 — _missing() now reads the INSTANCE MAP. Simulate a map that holds
    # exactly the listed boxes, so C3/C4 keep testing _missing's own rule and
    # make no AWS call (the map-vs-list contract is check_fleet_from_map's).
    _real_disc = _ir.discover_fleet
    _ir.discover_fleet = lambda *a, **k: {s: {"state": "stopped"} for s in uni}
    with tempfile.TemporaryDirectory() as tmp:
        real_ohlc = config.OHLC_DIR
        try:
            config.OHLC_DIR = tmp                 # empty tape: nothing landed
            eod_backfill.config.OHLC_DIR = tmp
            missing_all = eod_backfill._missing("2026-08-20")
        finally:
            config.OHLC_DIR = real_ohlc
            eod_backfill.config.OHLC_DIR = real_ohlc
            _ir.discover_fleet = _real_disc

    ghost_wakes = sorted(set(missing_all) & set(TERMINATED))
    check("C3 _missing() never returns a terminated box", not ghost_wakes,
          f"_missing() returned terminated boxes: {', '.join(ghost_wakes)} — "
          f"these get handed to the sat-out WAKE every night")
    check("C4 _missing() still reports a real gap",
          set(missing_all) == set(uni),
          f"an empty tape directory should leave every panel box short; got "
          f"{len(missing_all)} of {len(uni)} — the phase can no longer see a "
          f"failed harvest")

    # ── C5 v1.2 — a retired box's HISTORY is kept ─────────────────────────
    # These left the panel, so nothing else stops `s3_sweep --culled --apply`
    # from treating them like the 08-20 cull. They are not that: current engine.
    import s3_sweep
    exposed = [s for s in RETIRED_KEPT if not s3_sweep._is_protected(s)]
    check("C5 s3_sweep refuses a retired box whose history is kept",
          not exposed, f"s3_sweep would cull: {exposed}")
    lit = sorted(set(RETIRED_KEPT) - set(s3_sweep.ALWAYS_KEEP))
    check("C5 every retired box is in the ALWAYS_KEEP literal", not lit,
          f"not in ALWAYS_KEEP: {lit}")

    # ── C6 v1.4 — the HISTORY lists keep every retired box ────────────────
    import strategy_registry as sr
    main_kept = ["MU", "PLTR", "NVDA", "AMD", "META", "CRM", "AVGO"]
    gone_main = sorted(set(main_kept) - set(sr.MAIN_BOXES))
    check("C6 MAIN_BOXES keeps every retired mainline box", not gone_main,
          f"missing from MAIN_BOXES (their rows would read UNKN): {gone_main}")
    check("C6 TEST_BOXES keeps AAL", "AAL" in sr.TEST_BOXES, f"TEST_BOXES={sr.TEST_BOXES}")
    gone_since = sorted(s for s in ("NVDA", "AMD", "META", "CRM", "AVGO") if s not in sr.OTV5_SINCE)
    check("C6 OTV5_SINCE keeps the five retired OTV5 boxes", not gone_since, f"missing: {gone_since}")
    check("C6 a retired box's rows keep their lineage",
          all(sr.box_lineage(s, "2026-11-20") == sr.box_lineage("QQQ", "2026-11-20")
              for s in ("NVDA", "AMD", "META", "CRM", "AVGO")),
          f"NVDA 11-20 -> {sr.box_lineage('NVDA', '2026-11-20')}")

    # ── C7 v1.4 — the retirement declaration ──────────────────────────────
    rb = dict(getattr(config, "RETIRED_BOXES", {}) or {})
    undeclared = sorted(set(RETIRED_KEPT) - set(rb))
    check("C7 config.RETIRED_BOXES names every retired box", not undeclared, f"undeclared: {undeclared}")
    listed = sorted(set(rb) & (set(uni) | set(panel)))
    check("C7 no retired box is listed live", not listed, f"retired but listed: {listed}")
    check("C7 the 2026-11-27 retirements are dated", all(rb.get(s) == "2026-11-27" for s in
          ("NVDA", "AMD", "META", "CRM", "AVGO")), f"{rb}")

    print("=" * 68)
    if PROBLEMS:
        print(f"  {len(PROBLEMS)} problem(s): {PROBLEMS}")
        print("  The control repo and the fleet disagree about which boxes")
        print("  exist. Every phase that wakes, counts or scans reads this.")
        return 1
    print(f"  ALL GREEN - {len(uni)} boxes, mirrored, no ghost wakes, retired history kept")
    return 0


if __name__ == "__main__":
    sys.exit(main())
