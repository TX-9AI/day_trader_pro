#!/usr/bin/env python3
"""
day_trader_pro/tests/check_fade_verdicts.py  v1.0
v1.0  2027-01-01  dtp r641 / BRIEF.15 (REC-20261231-2) — NEW. The daily recap's FADE marker and FADE line carry one TAKE /
      PASS verdict per L-143f gate candidate for each FADE paper trade (tools/fade_view.py v1.1), by the frozen L-143f
      FORWARD_PREREG "Gates graded" rows: PI2 RV_OVER_IV skip when rv_iv >= 1.0, PI1 GAP_FILLED skip when gap_fill >=
      0.999, G7 PB_O skip when PB_O >= 0.7338824903664034 (thresholds.json; the prereg prints 0.7339). PASS = the gate
      would skip the trade. L-143f is a SEALED forward test: only the day's trade(s) get a verdict, never a tally.
      Stdlib only, fixture gate records, no S3, no box, no journal.
  V1  CANDIDATES is exactly the three prereg rows in the operator's order (id, field, frozen threshold)
  V2  each candidate at its threshold (>=: PASS), just below (TAKE), just above (PASS), far below / above; the text
      line's symbol (≥ / <) and the printed cut agree with the verdict, a G7 value that rounds to 0.7339 prints the
      frozen cut 0.7338825
  V3  gap filled vs not: gap_fill 1.0 (the recorder's "gap < 1 pt = filled") PASS, 0.62 / 0 TAKE
  V4  a missing field -> verdict None and "n/a (missing <field>)": absent key, None, "", text, NaN, inf, a bool; no gate
      record at all -> all three n/a; one missing field never changes the other two
  V5  the marker: the r640 lines unchanged, then exactly one line per candidate in order, each in the strict form
  V6  multiple trades: the day's FADE line gives each trade its OWN verdicts from its own gate record (not the DECISION
      line's), in trade order, inside that trade's sentence
  V7  a day with no trade row shows no verdict: DECLINE (with a gate), NO PLAN, TAKE with no row, TAKE refused by the
      paper fill, no DECISION line, a half day
  V8  NO TALLY: every rendered FADE text (markers, the day's line) carries no count / total / win rate / kept / skipped /
      cumulative / running / "so far" / "N of M" / "N/M" text; the verdict lines match the strict form exactly; no
      other tool or test-free path consumes the verdicts (only fade_view defines / calls verdicts, verdict_lines,
      CANDIDATES; scoreboard_weekly never imports fade_view) and fade_view neither prints nor logs
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "tools"))
FAILS, RAN = [], []
G7_CUT = 0.7338824903664034

GATE = {"day": "2027-01-04", "prior_close": 6890.0, "spx1544": 6915.2, "d": 1, "side": "P", "K_long": 6900,
        "K_short": 6885, "debit": 4.3, "debit_pct": 0.2867, "gap_pts": 12.3, "gap_go": 1, "snap_pts": 8.1,
        "snap_sig": 1.3, "gap_fill": 0.62, "rv": 0.142, "iv_em": 0.128, "rv_iv": 1.109, "PB_O": 0.88,
        "schema_version": "l143f_v1", "na": {}}
GATE2 = dict(GATE, rv_iv=0.81, gap_fill=1.0, PB_O=0.4121)


def notes(g, side="PUT", k="6900/6885", debit="4.30", payoff="9.88"):
    return ("fade_rule=fade_1545_v1 variant=A | paper_only | %s %s debit %s (long ask 9.1 - short bid 4.8 at 15:45:00) | "
            "settle official 6890.12 payoff %s | gate %s" % (side, k, debit, payoff, json.dumps(g, separators=(",", ":"))))


def row(g, tid="FADE-20270104-SPX", pnl=558.0, **kw):
    r = {"trade_id": tid, "symbol": "SPX", "strategy": "FADE", "paper_trade": 1, "option_side": "put",
         "strike": 6900.0, "long_strike": 6900.0, "short_strike": 6885.0, "spread_width": 15.0, "contracts": 1,
         "entry_premium": 4.30, "exit_premium": 9.88, "pnl_usd": pnl, "underlying_entry": 6915.2,
         "exit_reason": "fade_settled_official", "notes": notes(g)}
    r.update(kw)
    return r


TAKE_LINE = ("[fade] DECISION 2027-01-04 TAKE PUT 6900/6885 debit 4.30 spx1544 6915.20 prior 6890.00 gate="
             + json.dumps(dict(GATE, rv_iv=0.5, gap_fill=0.1, PB_O=0.1), separators=(",", ":")))
LINE_RE = re.compile(r"^L-143f (PI2 RV≥IV|PI1 gap filled|G7 %B): (?:(?:PASS \(skip\)|TAKE) · (rv_iv|gap_fill|PB_O) "
                     r"−?[0-9.e+]+ (?:≥|<) [0-9.]+|n/a \(missing (rv_iv|gap_fill|PB_O)\))$")
TALLY_RE = re.compile(r"(?i)\b(tally|tallies|count|counts|counted|total|totals|win ?rate|winrate|kept|skipped|"
                      r"cumulative|running|so far|to date|hit rate|record \d|\d+\s*(?:of|/)\s*\d+\s*(?:pass|take|days?|"
                      r"trades?))\b")


def ck(n, ok, msg=""):
    RAN.append(n)
    print(f"  {n:<4} {'PASS' if ok else 'FAIL'}  {msg}")
    if not ok:
        FAILS.append(n)


def vd(FV, g):
    return [(c[0], c[3]) for c in FV.verdicts(g)]


def main():
    import fade_view as FV
    cands = [(c[0], c[2], c[3]) for c in FV.CANDIDATES]
    ck("V1", cands == [("PI2", "rv_iv", 1.0), ("PI1", "gap_fill", 0.999), ("G7", "PB_O", G7_CUT)], "%r" % cands)

    cases, bad = [], []
    for cid, field, thr in (("PI2", "rv_iv", 1.0), ("PI1", "gap_fill", 0.999), ("G7", "PB_O", G7_CUT)):
        for v, want in ((thr, "PASS"), (thr - 1e-9, "TAKE"), (thr + 1e-9, "PASS"), (thr - 1e-6, "TAKE"),
                        (thr + 1e-6, "PASS"), (thr * 0.5, "TAKE"), (thr * 1.5, "PASS")):
            got = dict(vd(FV, {field: v}))[cid]
            cases.append(1)
            if got != want:
                bad.append((cid, v, got, want))
    txt = {v: FV.verdict_lines({"rv_iv": v, "gap_fill": v, "PB_O": v}) for v in (1.0, 0.999, 0.9989, 0.7339, 0.733882,
                                                                                   0.733883, 0.73, 0.7335, 0.74)}
    want_txt = {
        (1.0, 0): "L-143f PI2 RV≥IV: PASS (skip) · rv_iv 1 ≥ 1.0",
        (0.999, 1): "L-143f PI1 gap filled: PASS (skip) · gap_fill 0.999 ≥ 0.999",
        (0.9989, 1): "L-143f PI1 gap filled: TAKE · gap_fill 0.9989 < 0.999",
        (0.999, 0): "L-143f PI2 RV≥IV: TAKE · rv_iv 0.999 < 1.0",
        (0.7339, 2): "L-143f G7 %B: PASS (skip) · PB_O 0.7339 ≥ 0.7338825",
        (0.733882, 2): "L-143f G7 %B: TAKE · PB_O 0.733882 < 0.7338825",
        (0.733883, 2): "L-143f G7 %B: PASS (skip) · PB_O 0.733883 ≥ 0.7338825",
        (0.73, 2): "L-143f G7 %B: TAKE · PB_O 0.73 < 0.7339",
        (0.7335, 2): "L-143f G7 %B: TAKE · PB_O 0.7335 < 0.7339",
        (0.74, 2): "L-143f G7 %B: PASS (skip) · PB_O 0.74 ≥ 0.7339"}
    tbad = [(k, txt[k[0]][k[1]]) for k, w in want_txt.items() if txt[k[0]][k[1]] != w]
    ck("V2", not bad and not tbad and len(cases) == 21, "bad %r text %r" % (bad, tbad))

    ok3 = (dict(vd(FV, {"gap_fill": 1.0}))["PI1"] == "PASS" and dict(vd(FV, {"gap_fill": 0.62}))["PI1"] == "TAKE"
           and dict(vd(FV, {"gap_fill": 0}))["PI1"] == "TAKE" and dict(vd(FV, {"gap_fill": "1.0"}))["PI1"] == "PASS")
    ck("V3", ok3, "%r" % [vd(FV, {"gap_fill": x}) for x in (1.0, 0.62, 0)])

    miss = []
    for bad_v in ("<absent>", None, "", "n/a", float("nan"), float("inf"), float("-inf"), True, False, [], {}):
        for cid, field, _thr in cands:
            g = dict(GATE)
            if bad_v == "<absent>":
                g.pop(field)
            else:
                g[field] = bad_v
            v = dict(vd(FV, g))
            line = [x for x in FV.verdict_lines(g) if x.startswith("L-143f %s " % cid)]
            others = {c: v[c] for c, _f, _t in cands if c != cid}
            ref = {c: dict(vd(FV, GATE))[c] for c in others}
            if v[cid] is not None or line != ["L-143f %s %s: n/a (missing %s)" % (
                    cid, {"PI2": "RV≥IV", "PI1": "gap filled", "G7": "%B"}[cid], field)] or others != ref:
                miss.append((repr(bad_v), cid, v[cid], line))
    none_g = FV.verdict_lines(None)
    ck("V4", not miss and none_g == ["L-143f PI2 RV≥IV: n/a (missing rv_iv)", "L-143f PI1 gap filled: n/a (missing "
                                     "gap_fill)", "L-143f G7 %B: n/a (missing PB_O)"]
       and [x[3] for x in FV.verdicts({})] == [None, None, None], "%r / %r" % (miss[:4], none_g))

    mk = FV.marker_text(row(GATE), None).split("\n")
    want5 = ["L-143f PI2 RV≥IV: PASS (skip) · rv_iv 1.109 ≥ 1.0", "L-143f PI1 gap filled: TAKE · gap_fill 0.62 < 0.999",
             "L-143f G7 %B: PASS (skip) · PB_O 0.88 ≥ 0.7339"]
    mk_nog = FV.marker_text(row(GATE, notes=notes(GATE).split(" | gate ")[0]), None).split("\n")
    ck("V5", len(mk) == 8 and mk[0] == "FADE · PAPER (15:45 → 16:00 settle)" and mk[4].startswith("gap +12.3 ")
       and mk[5:] == want5 and all(LINE_RE.match(x) for x in mk[5:])
       and len(mk_nog) == 8 and mk_nog[4] == "gate features: not recorded"
       and mk_nog[5:] == FV.verdict_lines(None), "%r / %r" % (mk, mk_nog))

    D = "2027-01-04"
    r1 = row(GATE, tid="FADE-20270104-SPX")
    r2 = row(GATE2, tid="FADE-20270104-SPX-2", pnl=-430.0, exit_premium=0.0,
             notes=notes(GATE2, payoff="0.00"))
    st = FV.status_line(D, [r1, r2], [TAKE_LINE], "SPX.journal.gz", False)
    parts = st.split(" This trade: ")
    v1 = "; ".join(want5)
    v2 = "; ".join(["L-143f PI2 RV≥IV: TAKE · rv_iv 0.81 < 1.0", "L-143f PI1 gap filled: PASS (skip) · gap_fill 1 ≥ "
                    "0.999", "L-143f G7 %B: TAKE · PB_O 0.4121 < 0.7339"])
    ok6 = (len(parts) == 3 and parts[1].startswith(v1 + ". PUT spread 6900/6885 bought at") and parts[2] == v2 + "."
           and "rv_iv 0.5 " not in st and "PB_O 0.1 " not in st
           and FV.marker_text(r2, FV.parse_decision(TAKE_LINE)).split("\n")[5:] == v2.split("; "))
    ck("V6", ok6, st if not ok6 else "")

    nt = [FV.status_line(D, [], ['[fade] DECISION 2027-01-04 DECLINE stale leg gate=' + json.dumps(GATE)], "j", False),
          FV.status_line(D, [], ["[fade] DECISION 2027-01-04 NO PLAN no SPX 15:44 bar"], "j", False),
          FV.status_line(D, [], [TAKE_LINE], "j", False),
          FV.status_line(D, [], [TAKE_LINE, "[fade] 2027-01-04 NOT FILLED (debit above limit) - no trade today"], "j",
                         False),
          FV.status_line(D, [], [], "no SPX.journal.gz; no SPX.txt", False),
          FV.status_line("2027-11-26", [], [], "half day", True)]
    fd = FV.fade_day(D, [], True, False, base="/nonexistent_check_fade_verdicts")
    ck("V7", all("L-143f" not in s and "PASS (skip)" not in s and "This trade:" not in s for s in nt)
       and "L-143f" not in fd["status"] and fd["rows"] == [], "\n        ".join(s for s in nt if "L-143f" in s))

    rendered = [st] + [FV.marker_text(r, FV.parse_decision(TAKE_LINE)) for r in (r1, r2)] + nt + [
        FV.status_line(D, [row({})], [], "j", False), FV.marker_text(row({}), None)]
    tallies = sorted({m.group(0) for s in rendered for m in TALLY_RE.finditer(s)})
    vlines = [x for s in rendered for x in re.split(r"\n|; |This trade: |\. (?=[A-Z])", s) if x.startswith("L-143f")]
    strict_bad = [x for x in vlines if not LINE_RE.match(x.rstrip("."))]
    users = []
    for p in glob.glob(os.path.join(REPO, "tools", "*.py")) + glob.glob(os.path.join(REPO, "tools", "*.sh")) + \
            glob.glob(os.path.join(REPO, "*.py")):
        if os.path.basename(p) == "fade_view.py":
            continue
        s = open(p, encoding="utf-8", errors="replace").read()
        if re.search(r"\b(verdicts|verdict_lines|CANDIDATES)\b", s) and "fade_view" in s:
            users.append(os.path.basename(p))
    sw = open(os.path.join(REPO, "tools", "scoreboard_weekly.py"), encoding="utf-8").read()
    fv = open(os.path.join(REPO, "tools", "fade_view.py"), encoding="utf-8").read()
    code = "\n".join(l for l in fv.split('"""', 2)[2].splitlines() if not l.lstrip().startswith("#"))
    ck("V8", not tallies and len(vlines) == 18 and not strict_bad and not users and "fade_view" not in sw
       and not re.search(r"\bprint\(|\blogging\b|\blog\.|open\([^)]*['\"][wa]", code),
       "tally text %r / strict misses %r / users %r / lines %d" % (tallies, strict_bad, users, len(vlines)))

    print()
    if FAILS:
        print("RED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
        return 1
    print("GREEN — each FADE paper trade carries one TAKE / PASS verdict per L-143f candidate by the frozen prereg rules "
          "(PI2 rv_iv >= 1.0, PI1 gap_fill >= 0.999, G7 PB_O >= 0.7338825), n/a naming a missing field, only on a "
          "traded day, and never a tally (V1-V8)")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:                                   # noqa: BLE001
        print(f"\nRED — the gate could not run: {type(exc).__name__}: {exc}")
        sys.exit(1)
