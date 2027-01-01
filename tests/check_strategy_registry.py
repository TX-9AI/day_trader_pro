#!/usr/bin/env python3
"""
tests/check_strategy_registry.py  v1.9
v1.9  2027-01-01  dtp r643 / REG.1 (control's missing half of OTV5 r246 FADE.3) — R13 (new): PAPER ONLY IS ITS OWN CLASS, AND
      dtp's OWN SETUP LISTS MUST DECODE. OTV5 r246 (HEAD from 2026-12-31 22:14 UTC) added FADE, paper only; dtp r640 (its
      brief half, landed first) put it in config.PAPER_SETUPS and never in strategy_registry, and its suite ran against
      OTV5 r245, so R2 / R11 went red only after both had landed. R13: (a) strategy_registry.PAPER is exactly OTV5's
      paper-only setups (a box flag schema key with no `on` value, or execution/order_router.NEVER_LIVE, both by ast),
      except a dtp name whose config.PAPER_SETUPS first day is still ahead (its dtp half may land first); (b) PAPER ==
      config.PAPER_SETUPS; (c) each PAPER name decodes to its own code, status PAPER_ONLY, in no other table, never in
      config.LIVE_SETUPS or setups_on; (d) the OTV5 boxes whose flag file sets its key to paper_only are exactly its
      config box, and its code is the pinned PAPER_CODES one (FADE -> FADE); (e) config.LIVE_SETUPS are LIVE REGISTRY names and config.RETIRED_SETUPS decode as RETIRED (what
      would have turned r640's own suite red, whatever OTV5's HEAD); (f) trade_report's PROVENANCE names a FADE row
      neither UNREGISTERED nor RETIRED. R5 accepts an OTV5-only PAPER name (otv4 is frozen); R11's live set leaves the
      paper-only setups out. Red on r642 (83e6ace) at R2, R11, R13; green on strategy_registry v1.15.
v1.8  2026-11-23  dtp r579 / TRIM.2 (control's half of OTV5 r153) — HISTORY_CODES gains LiquidityHunt -> HUNT and OGAP -> OGAP:
      OTV5 r153 makes both DORMANT with no switch (OGAP's schema key gone), so R11 wants them out of REGISTRY and R12 wants
      their rows still decoded. Red on ad4ca34 at R11 once OTV5 r153 is HEAD (LiquidityHunt, OGAP listed, not active);
      red here on OTV5 r152 (both still active there), so OTV5 r153 lands first. R5: a code the frozen otv4 mirror lacks
      is allowed for a LIVE name or a HISTORICAL name whose only lineage is OTV5 (OGAP; otv4 is frozen and never saw it).
v1.7  2026-11-22  dtp r577 / OGAP.4 (control's half of OTV5 r149) — R11 READS THE BOX FLAG SCHEMA TOO. OTV5 r148 put the
      per-box setup roster in utils/box_flags.py SCHEMA, and r149 moves OGAP there: its plan_state.TABLE default is FLAG
      (no ACTIVE literal; the default is the schema's `ogap`, on). R11's OTV5 active set is now the TABLE's ACTIVE HOUR
      rows PLUS every schema setup whose default is on, both read by ast (nothing of OTV5 imported), and every schema
      setup, whatever its default, must have a REGISTRY code (the design's "every schema setup has a REGISTRY code").
      Green on OTV5 r146 / r148 (no schema key; OGAP an ACTIVE literal) and on r149 (OGAP a schema setup). No mirror:
      nothing compares a default with a copy of it.
v1.6  2026-11-14  r556 / WS.3 TRIM — HISTORY_CODES gains Breakout -> BRKO: OTV5 r110 makes Breakout DORMANT (off the roster), so R11 wants it out of REGISTRY and R12 wants its rows still decoded. Red on db948ac at R11 once OTV5 r110 is HEAD (Breakout listed, not active).
v1.5  2026-11-09  r544 / RETIRE.5 — HISTORY_CODES gains GEXPinButterfly -> GEXB: OTV5 r103 removes the GEX pin butterfly, so
      R11 wants it out of REGISTRY and R12 wants its old rows still decoded. R11 was red on f779abb (the fly DORMANT in
      OTV5 r97's TABLE, still listed LIVE here); green on strategy_registry v1.8.
v1.4  2026-10-31  r519 — PARK REGISTERED; RETIRED STRATEGIES DECODE BUT ARE NOT LISTED. The operator, on R5: "No to
      PARC & it was never an active strategy. Also, don't list the retired strategies either. They're no longer
      relevant to this repo." R2 now also scans the OTV5 tree (DTP_OTV5_DIR, default ~/OTV5) - every name it
      declares decodes, except PARC (NOT_REGISTERED, by that ruling). R4 checks HISTORICAL: no name in both maps,
      every successor a known name, REGISTRY all LIVE. R5: the frozen otv4/query.py mirror is HISTORY - every code
      it holds must decode the same here; a code it lacks is allowed only for a LIVE OTV5-era entry (PARK; otv4 is
      frozen and will never gain it). R11 (new): REGISTRY == OTV5 plan_state's ACTIVE trading plans minus PARC,
      code("PARK") == "PARK", PARC unregistered. R12 (new): history still reads - each retired name keeps its old
      code, status RETIRED, an old ORB row still labels OTV4/ORBS, and trade_report's PROVENANCE block calls it
      RETIRED, never UNREGISTERED. Born red on 5d1ff71 at R2, R4, R11, R12.
v1.3  2026-10-25  r508 / OPS.73 — R10: a box repointed to OTV5 is OTV5 from its OTV5_SINCE day and its old engine
      before it - an UNTAGGED row on SOFI dated before 10-25 is TEST, on/after OTV5; on NVDA OTV4 then OTV5; a box not
      repointed (QQQ until declared) keeps its declaration; an undated row keeps the old map; a tag still wins; and
      warehouse_coverage._lineage_of grades by the day (OTV5 boxes are NOT USED on eod / liquidity_ledger from
      their repoint day). BORN RED on strategy_registry v1.4 (no box_lineage; SOFI resolved TEST on 10-26).
v1.2  2026-10-25  r503 / OPS.68 — R9: a row tagged "OTV5" resolves to OTV5 on a MAIN box, a TEST box and an
      undeclared one, before and after TEST_EPOCH; the old tags still resolve as before. BORN RED on
      strategy_registry v1.3 (a tagged OTV5 row on QQQ resolved to OTV4 by the box map).
v1.1  2026-10-03  r460 / OPS.65 — TEST_DECLARED gains OpeningRangeCreditSpread (OTV4TEST
      r203). BORN RED at R2 (UNREGISTERED) before strategy_registry v1.3.
v1.0  2026-09-25  r426 / OPS.50 — TWO ENGINES, ONE CORPUS, ONE REGISTRY.

  🔑 R6 IS THE SHIP-BLOCKER. An untagged trade dated on or after TEST_EPOCH
  must resolve to UNKN, never to MAIN. Defaulting-to-mine is how a corpus gets
  contaminated, and the whole point of the lineage tag is that a row we cannot
  attribute is SAID so rather than quietly added to the production numbers.

  🔴 R5 IS THE DRIFT CATCHER, AND IT IS BORN FROM A DRIFT THAT ALREADY
  HAPPENED. `_STRAT_ABBR` lived in dtp/trade_report.py (8 entries) AND
  otv4/query.py (10); the shared 8 agreed but CondorManagement/CMGT and
  CreditRoll/ROLL existed only in otv4, and nothing noticed. query.py runs on a
  BOX and cannot import control, so a mirrored copy is unavoidable — a gate
  pinning them is the answer, exactly as test_panel_mirror pins UNIVERSE across
  three repos.

  ⚠️ R3 GUARDS A RULE THAT CHANGED MEANING. r202: an unknown strategy is
  TRUNCATED, NEVER DROPPED, because a blank column hides it. True — but
  `n[:4].upper()` was safe with one engine and is not with two, where
  LiquidityHunt -> "LIQU" and Breakout -> "BREA" read as real codes. R3 demands
  the fallback stay non-blank AND stay obviously unregistered.
"""
import ast
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

OTV4 = os.environ.get("OT_OTV4_ROOT", os.path.expanduser("~/options-trader-v4"))
OTV5 = os.environ.get("DTP_OTV5_DIR", os.path.expanduser("~/OTV5"))       # v1.4

# v1.4 — declared by OTV5 code and deliberately NOT registered. The operator, 2026-10-31: "No to PARC & it was never
# an active strategy." Its rows (log mode only) render the visibly unregistered "?PAR".
NOT_REGISTERED = ("PARC",)

# v1.4 — the codes the retired strategies have always printed. R12 pins them: a month of S3 rows decodes through these.
HISTORY_CODES = {"ORBStrategy": "ORBS", "VOLT": "VOLT", "ATPButterfly": "ATPB", "SweepCreditSpread": "SWPT",
                 "TrendCreditSpread": "TCST", "OpeningRangeCreditSpread": "ORCS", "IronCondorStrategy": "CNDR",
                 "SweepReversal": "SWPR", "ContinuationStrategy": "CONT",
                 "GEXPinButterfly": "GEXB",   # v1.5 (r544, RETIRE.5): the GEX pin fly is history
                 "Breakout": "BRKO",          # v1.6 (WS.3 TRIM): Breakout is dormant, its rows decode
                 "LiquidityHunt": "HUNT",     # v1.8 (r579, TRIM.2): the Hunt is retired, its rows decode
                 "OGAP": "OGAP"}              # v1.8 (r579, TRIM.2): OGAP is retired, its rows decode

# v1.9 (r643) — the codes the paper-only setups print, pinned here (as HISTORY_CODES) so a changed code goes red.
PAPER_CODES = {"FADE": "FADE"}                # OTV5 r246 FADE.3: the 15:45 SPX trend fade, paper only

# 📊 MEASURED from the SOFI box 2026-09-25, not assumed: the strategy names
# TEST declares. If TEST adds one, R2 goes red until it is registered — which
# is the point, since a new TEST strategy entering the corpus unannounced is
# now the expected case rather than the exotic one (r421 / IronCondorStrategy).
# 📊 From the TEST tree's own admission table (position_manager._DEFAULT_RULES)
# plus every strategy="..." literal and SELECT strategy FROM trades on that box,
# supplied by the peer session 2026-09-25 at OTV4TEST r139 / 252b44d.
# ⚠️ I FIRST READ THESE OFF CLASS NAMES AND TWO WERE WRONG: the strings that
# tree actually WRITES are "VOLT" and "ATPButterfly", not "VoltStrategy" and
# "ATPButterflyStrategy". A registry keyed on a class name matches nothing a
# producer emits, which would have shown every VOLT trade as unregistered.
TEST_DECLARED = ("ORBStrategy", "RunawayContinuation", "GEXPinButterfly",
                 "SweepCreditSpread", "TrendCreditSpread", "IronCondorStrategy",
                 "LiquidityHunt", "VOLT", "ATPButterfly", "Breakout",
                 # r460 — OTV4TEST r203 (PREM.1): the opening range credit spread,
                 # written as strategy="OpeningRangeCreditSpread" from 2026-10-05.
                 "OpeningRangeCreditSpread")

_fails = []


def ck(tag, ok, msg=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {tag}  {msg}")
    if not ok:
        _fails.append(tag)


def _mirror_map(path):
    s = open(path, encoding="utf-8", errors="replace").read()
    m = re.search(r"_STRAT_ABBR\s*=\s*\{(.*?)\n\}", s, re.S)
    if not m:
        return None
    return dict(re.findall(r'"([^"]+)"\s*:\s*"([^"]+)"', m.group(1)))


def _declared(tree):
    """Strategy names a tree's strategy/*.py declare (name = "..."), capitalised only."""
    import glob
    decl = set()
    for f in glob.glob(os.path.join(tree, "strategy", "*.py")):
        src = open(f, encoding="utf-8", errors="replace").read()
        decl |= set(re.findall(r'name\s*=\s*"([A-Za-z0-9_]+)"', src))
    return {d for d in decl if d and d[0].isupper()}


def _otv5_schema_setups():
    """v1.7 — {setup: default} from OTV5 utils/box_flags.py SCHEMA (Key(key, setup, allowed, default) calls), by ast;
    {} when the file or the schema is absent (OTV5 before r148)."""
    return {s: v[2] for s, v in _otv5_schema_rows().items()}


def _otv5_schema_rows():
    """v1.9 — {setup: (key, can_go_live, default)} from OTV5 utils/box_flags.py SCHEMA, by ast. can_go_live is False only
    when `allowed` is a literal tuple without "on" (r246: fade = (OFF, PAPER_ONLY)); a named tuple (LANES) can."""
    path = os.path.join(OTV5, "utils", "box_flags.py")
    if not os.path.exists(path):
        return {}
    tree = ast.parse(open(path, encoding="utf-8").read())
    names = {}
    for node in tree.body:                                     # NAME = "on"  and  ON, OFF = "on", "off"
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1):
            continue
        t, v = node.targets[0], node.value
        if isinstance(t, ast.Name) and isinstance(v, ast.Constant) and isinstance(v.value, str):
            names[t.id] = v.value
        elif isinstance(t, ast.Tuple) and isinstance(v, ast.Tuple) and len(t.elts) == len(v.elts):
            for a, b in zip(t.elts, v.elts):
                if isinstance(a, ast.Name) and isinstance(b, ast.Constant) and isinstance(b.value, str):
                    names[a.id] = b.value
    for node in ast.walk(tree):
        tgt = getattr(node, "target", None) or (node.targets[0] if isinstance(node, ast.Assign) else None)
        if isinstance(tgt, ast.Name) and tgt.id == "SCHEMA" and isinstance(node.value, ast.Dict):
            out = {}
            val = lambda e: names.get(e.id) if isinstance(e, ast.Name) else getattr(e, "value", None)
            for v in node.value.values:
                if isinstance(v, ast.Call) and len(v.args) >= 2:
                    setup = v.args[1].value
                    d = v.args[3] if len(v.args) >= 4 else None
                    dv = val(d) if d is not None else "on"
                    a = v.args[2] if len(v.args) >= 3 else None
                    live = not (isinstance(a, ast.Tuple) and "on" not in [val(e) for e in a.elts])
                    out[setup] = (v.args[0].value, live, dv)
            return out
    return {}


def _otv5_never_live():
    """v1.9 — OTV5 execution/order_router.NEVER_LIVE (r246), by ast; () when absent."""
    path = os.path.join(OTV5, "execution", "order_router.py")
    if not os.path.exists(path):
        return ()
    for node in ast.walk(ast.parse(open(path, encoding="utf-8").read())):
        tgt = getattr(node, "target", None) or (node.targets[0] if isinstance(node, ast.Assign) else None)
        if isinstance(tgt, ast.Name) and tgt.id == "NEVER_LIVE" and isinstance(node.value, (ast.Tuple, ast.List)):
            return tuple(e.value for e in node.value.elts if isinstance(e, ast.Constant))
    return ()


def _otv5_paper_only():
    """v1.9 — the OTV5 setups that cannot trade cash: a schema key with no `on` value, or NEVER_LIVE."""
    return {s for s, (k, live, d) in _otv5_schema_rows().items() if not live} | set(_otv5_never_live())


def _otv5_boxes_set(key, value):
    """v1.9 — the OTV5 deploy/box_flags/<BOX> files with the line `key = value` (README excluded)."""
    import glob
    rx = re.compile(r"^" + re.escape(key) + r"[ \t]*=[ \t]*" + re.escape(value) + r"[ \t]*(#.*)?$", re.M)
    return {os.path.basename(f) for f in glob.glob(os.path.join(OTV5, "deploy", "box_flags", "*"))
            if os.path.basename(f) != "README" and rx.search(open(f, encoding="utf-8", errors="replace").read())}


def _otv5_active_trades():
    """OTV5 strategy/plan_state.TABLE rows whose default is ACTIVE in the HOUR category (a trading plan, not a
    management plan), read by ast - nothing of OTV5 is imported."""
    path = os.path.join(OTV5, "strategy", "plan_state.py")
    tree = ast.parse(open(path, encoding="utf-8").read())
    for node in ast.walk(tree):
        tgt = getattr(node, "target", None) or (node.targets[0] if isinstance(node, ast.Assign) else None)
        if isinstance(tgt, ast.Name) and tgt.id == "TABLE" and isinstance(node.value, ast.Dict):
            out = set()
            for k, v in zip(node.value.keys, node.value.values):
                state, cat = (e.id if isinstance(e, ast.Name) else getattr(e, "value", None) for e in v.elts[1:3])
                if state == "ACTIVE" and cat == "HOUR":
                    out.add(k.value)
            return out
    raise RuntimeError(f"no TABLE in {path}")


def main():
    try:
        import strategy_registry as SR
    except Exception as exc:                                   # noqa: BLE001
        for t in ("R1", "R2", "R3", "R4", "R5", "R6", "R7"):
            ck(t, False, f"strategy_registry absent ({exc})")
        print(f"\nRED — {len(_fails)} check(s) failed: {' '.join(_fails)}")
        return 1

    # ── R1 — codes are unique and uniformly four characters ────────────────
    codes = SR.CODES
    dupes = {c for c in codes.values() if list(codes.values()).count(c) > 1}
    wrong = {n: c for n, c in codes.items() if len(c) != 4}
    ck("R1", not dupes and not wrong,
       f"{len(codes)} code(s), all unique and 4 chars"
       if not dupes and not wrong
       else f"duplicates={sorted(dupes)} wrong-width={wrong}")

    # ── R2 — every strategy either engine declares is registered ───────────
    # v1.4 — and OTV5's tree, the one that trades. "Registered" here means DECODES (REGISTRY or HISTORICAL).
    missing = []
    try:
        d5 = _declared(OTV5)
        if not d5:
            raise RuntimeError(f"no strategy names under {OTV5}/strategy - set DTP_OTV5_DIR")
        decl = _declared(OTV4) | d5 | set(TEST_DECLARED)
        missing = sorted(decl - set(codes) - set(NOT_REGISTERED))
    except Exception as exc:                                   # noqa: BLE001
        missing = [f"(could not scan: {exc})"]
    ck("R2", not missing,
       "every declared strategy in OTV5's and otv4's trees and TEST's measured set decodes (PARC excepted by "
       "ruling)" if not missing else f"UNREGISTERED: {missing}")

    # ── R3 — an unknown name renders non-blank AND obviously unregistered ──
    got = SR.code("LiquidityHuntNewThing")
    blank = SR.code("")
    ck("R3", got.startswith(SR.UNREGISTERED_PREFIX) and got != "" and blank != "",
       f"unregistered renders {got!r} (r202: never blank; r426: never a "
       f"plausible code like 'LIQU')")

    # ── R4 — a retired entry names the live strategy that replaced it ──────
    # v1.4 — retired names live in HISTORICAL (decode only). A successor may itself be retired since (SweepReversal ->
    # SweepCreditSpread), but it must be a KNOWN name; and nothing is both listed and retired.
    bad = []
    hist = getattr(SR, "HISTORICAL", None)
    if not isinstance(hist, dict):
        bad.append("no HISTORICAL decode table - retired strategies are still listed in REGISTRY")
        hist = {}
    bad += [f"{n} is {st} in REGISTRY" for n, (c, st, lins, sup) in SR.REGISTRY.items() if st != SR.LIVE]
    bad += [f"{n} in both maps" for n in set(SR.REGISTRY) & set(hist)]
    bad += [f"{n}->{h[2]!r}" for n, h in hist.items() if h[2] and h[2] not in SR.REGISTRY and h[2] not in hist]
    bad += [f"{n} status {SR.status(n)}" for n in hist if SR.status(n) != SR.RETIRED]
    ck("R4", not bad,
       f"REGISTRY all LIVE; {len(hist)} retired name(s) decode-only, successors known (r240: struck, not deleted)"
       if not bad else f"{bad}")

    # ── R5 — THE MIRROR. dtp registry == otv4 query.py ─────────────────────
    qp = os.path.join(OTV4, "query.py")
    mirror = _mirror_map(qp) if os.path.exists(qp) else None
    if mirror is None:
        ck("R5", False, f"cannot read _STRAT_ABBR from {qp} — the mirror is "
                        f"unverifiable, which is not the same as agreeing")
    else:
        # v1.4 — otv4 is FROZEN (OTV5 since 10-24), so its mirror is history: every code it prints must decode the
        # same here, and an entry it lacks is allowed only if it is LIVE in OTV5's era (PARK, r519).
        diff = {k: (codes.get(k), mirror.get(k)) for k in mirror if codes.get(k) != mirror.get(k)}
        # v1.8 (r579): or a HISTORICAL name that only ever ran on OTV5 (OGAP, retired by OTV5 r153; otv4 never saw it)
        o5_only = {n for n, h in getattr(SR, "HISTORICAL", {}).items() if tuple(h[1]) == (SR.OTV5,)}
        o5_only |= {n for n, h in getattr(SR, "PAPER", {}).items() if tuple(h[1]) == (SR.OTV5,)}   # v1.9 (r643): FADE
        extra = sorted(k for k in set(codes) - set(mirror) if k not in SR.REGISTRY and k not in o5_only)
        ck("R5", not diff and not extra,
           f"all {len(mirror)} codes in the frozen otv4/query.py decode the same here; OTV5-era only: "
           f"{sorted(set(codes) - set(mirror))}"
           if not diff and not extra else f"DRIFT: {diff} unmirrored non-live: {extra}")

    # ── R6 — SHIP-BLOCKER: untagged + on/after TEST_EPOCH is NEVER MAIN ────
    after = SR.resolve_lineage({"strategy": "ORBStrategy"}, "2026-09-26")
    before = SR.resolve_lineage({"strategy": "ORBStrategy"}, "2026-09-10")
    tagged = SR.resolve_lineage({"strategy": "ORBStrategy", "lineage": "TEST"},
                                "2026-09-26")
    ck("R6", after == SR.UNKNOWN and before == SR.MAIN and tagged == SR.TEST,
       f"untagged after {SR.TEST_EPOCH} -> {after} (must be UNKN, never MAIN); "
       f"untagged before -> {before}; tagged -> {tagged}")

    # ── R7 — the rollup keys on (lineage, code), asked of the SOURCE ───────
    tr = os.path.join(ROOT, "trade_report.py")
    src = open(tr, encoding="utf-8", errors="replace").read()
    bare = re.search(r'bucket\(trades,\s*"strategy"\)', src)
    keyed = 'bucket(trades, "_strat_key")' in src
    ck("R7", keyed and not bare,
       "by_strategy buckets on the lineage-qualified key"
       if keyed and not bare
       else f"keyed={keyed} bare_strategy_bucket={bool(bare)} — a bare "
            f"strategy bucket sums MAIN and TEST into one row")

    # ── R8 — every fleet box is declared to an engine ─────────────────────
    # 🔴 THE MAP IS A STOPGAP AND STOPGAPS ROT SILENTLY. Until both producers
    # write a lineage field, an undeclared box's trades read UNKN. That is the
    # correct failure but a useless report, so a box added to UNIVERSE and not
    # classified here must go RED rather than quietly produce UNKN rows. This
    # is the same shape as OPS.47's F4: the fleet grows on its own now.
    try:
        import config
        uni = set(getattr(config, "UNIVERSE", ()))
        declared = set(SR.MAIN_BOXES) | set(SR.TEST_BOXES)
        overlap = set(SR.MAIN_BOXES) & set(SR.TEST_BOXES)
        missing = sorted(uni - declared)
        ck("R8", not missing and not overlap,
           f"all {len(uni)} UNIVERSE box(es) declared to an engine "
           f"(TEST={list(SR.TEST_BOXES)})"
           if not missing and not overlap
           else f"undeclared={missing} in-both={sorted(overlap)} — their trades "
                f"would read UNKN")
    except Exception as exc:                                   # noqa: BLE001
        ck("R8", False, f"cannot compare against config.UNIVERSE ({exc})")

    # ── R9 (v1.2) — the OTV5 tag is its own engine, wherever the box is ──────
    try:
        _o5 = getattr(SR, "OTV5", "OTV5")
        got = {(sym, day): SR.resolve_lineage({"strategy": "Breakout", "lineage": "OTV5", "symbol": sym}, day)
               for sym in ("QQQ", "SOFI", "ZZZZ") for day in ("2026-09-10", "2026-10-26")}
        bad = {k: v for k, v in got.items() if v != _o5}
        old = (SR.resolve_lineage({"lineage": "OTV4", "symbol": "SOFI"}, "2026-10-26") == SR.MAIN
               and SR.resolve_lineage({"lineage": "TEST", "symbol": "QQQ"}, "2026-10-26") == SR.TEST)
        ck("R9", _o5 == "OTV5" and _o5 in SR.LINEAGES and not bad and old,
           "a tagged OTV5 row is OTV5 on every box and date; OTV4 and TEST tags unchanged"
           if (not bad and old and _o5 in SR.LINEAGES) else f"misresolved={bad} old_tags_ok={old}")
    except Exception as exc:                                   # noqa: BLE001
        ck("R9", False, f"{type(exc).__name__}: {exc}")

    # ── R10 (v1.3) — a repointed box is OTV5 from its repoint day, its old engine before it ──
    try:
        bl = SR.box_lineage
        since = SR.OTV5_SINCE
        cases = {("SOFI", "2026-10-24"): SR.TEST, ("SOFI", since["SOFI"]): SR.OTV5, ("SOFI", "2026-11-02"): SR.OTV5,
                 ("NVDA", "2026-10-23"): SR.MAIN, ("NVDA", "2026-10-26"): SR.OTV5, ("SOFI", None): SR.TEST,
                 ("NVDA", None): SR.MAIN, ("ZZZZ", "2026-10-26"): None}
        undeclared = [b for b in SR.MAIN_BOXES if b not in since][:1]
        if undeclared:
            cases[(undeclared[0], "2026-10-26")] = SR.MAIN
        bad = {k: (bl(*k), v) for k, v in cases.items() if bl(*k) != v}
        rows = {("SOFI", "2026-10-24"): SR.TEST, ("SOFI", "2026-10-26"): SR.OTV5, ("NVDA", "2026-10-26"): SR.OTV5}
        bad_rows = {k: SR.resolve_lineage({"strategy": "Breakout", "symbol": k[0]}, k[1]) for k in rows
                    if SR.resolve_lineage({"strategy": "Breakout", "symbol": k[0]}, k[1]) != rows[k]}
        tag_wins = SR.resolve_lineage({"lineage": "OTV4", "symbol": "NVDA"}, "2026-10-26") == SR.MAIN
        import warehouse_coverage as WC
        cov = (WC._lineage_of("NVDA", "2026-10-26") == SR.OTV5 and WC._lineage_of("NVDA", "2026-10-23") == SR.MAIN
               and WC._lineage_of("SOFI", "2026-10-24") == SR.TEST)
        ck("R10", not bad and not bad_rows and tag_wins and cov,
           "repointed boxes are OTV5 from their day, old engine before; tags win; coverage grades by day"
           if not (bad or bad_rows) and tag_wins and cov else f"box={bad} rows={bad_rows} tag={tag_wins} cov={cov}")
    except Exception as exc:                                   # noqa: BLE001
        ck("R10", False, f"{type(exc).__name__}: {exc}")

    # ── R11 (v1.4) — the LISTED set is what OTV5 trades: ACTIVE plans, PARK registered, PARC and retired not ──
    # v1.7: plus every box flag schema setup whose default is on; every schema setup has a code
    try:
        sch = _otv5_schema_setups()
        act = (_otv5_active_trades() | {s for s, d in sch.items() if d == "on"}) - set(NOT_REGISTERED) \
            - _otv5_paper_only()                              # v1.9 (r643): paper only is never the live set
        unreg = sorted(s for s in sch if not SR.is_registered(s))
        listed = set(SR.REGISTRY)
        retired_listed = sorted(listed & set(HISTORY_CODES))
        ok = (listed == act and SR.code("PARK") == "PARK" and not SR.is_registered("PARC")
              and SR.code("PARC").startswith(SR.UNREGISTERED_PREFIX) and not retired_listed and not unreg)
        ck("R11", ok,
           f"REGISTRY == OTV5 ACTIVE trading plans {sorted(act)}; PARK -> PARK; PARC unregistered"
           if ok else f"listed-not-active={sorted(listed - act)} active-not-listed={sorted(act - listed)} "
                      f"PARK={SR.code('PARK')!r} PARC={SR.code('PARC')!r} retired-listed={retired_listed} "
                      f"schema-unregistered={unreg}")
    except Exception as exc:                                   # noqa: BLE001
        ck("R11", False, f"{type(exc).__name__}: {exc}")

    # ── R12 (v1.4) — HISTORY STILL READS. Retired is not listed, but every old row decodes as before ──
    try:
        wrong = {n: SR.code(n) for n, c in HISTORY_CODES.items() if SR.code(n) != c or not SR.is_registered(n)}
        not_ret = sorted(n for n in HISTORY_CODES if SR.status(n) != SR.RETIRED)
        lab = SR.label({"strategy": "ORBStrategy", "symbol": "QQQ"}, "2026-09-10")
        import io
        from contextlib import redirect_stdout
        import trade_report as TR
        buf = io.StringIO()
        with redirect_stdout(buf):
            TR.lineage_block([{"strategy": "ORBStrategy", "_lineage": SR.MAIN},
                              {"strategy": "PARK", "_lineage": SR.OTV5}])
        prov = buf.getvalue()
        ok = (not wrong and not not_ret and lab == "OTV4/ORBS" and "ORBS ORBStrategy is RETIRED" in prov
              and "history only" in prov and "UNREGISTERED" not in prov and "None" not in prov)
        ck("R12", ok,
           "retired names decode to their old codes, read RETIRED, ORB history labels OTV4/ORBS, PROVENANCE says "
           "'history only', nothing UNREGISTERED" if ok else
           f"wrong={wrong} not_retired={not_ret} label={lab} provenance={prov!r}")
    except Exception as exc:                                   # noqa: BLE001
        ck("R12", False, f"{type(exc).__name__}: {exc}")

    # ── R13 (v1.9) — PAPER ONLY IS ITS OWN CLASS: decodes, never LIVE, never cash; dtp's own lists decode ──
    try:
        import config
        from datetime import datetime
        from zoneinfo import ZoneInfo
        today = datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")
        paper = getattr(SR, "PAPER", None)
        bad = []
        if not isinstance(paper, dict):
            bad.append("no strategy_registry.PAPER table")
            paper = {}
        cps = dict(getattr(config, "PAPER_SETUPS", {}) or {})
        o5p, rows = _otv5_paper_only(), _otv5_schema_rows()
        ahead = {n for n in set(paper) - o5p if n in cps and str(cps[n][1]) > today}
        if o5p != set(paper) - ahead:                                                          # (a)
            bad.append(f"OTV5 paper-only {sorted(o5p)} != PAPER {sorted(paper)} (ahead of OTV5: {sorted(ahead)})")
        if set(paper) != set(cps):                                                             # (b)
            bad.append(f"PAPER {sorted(paper)} != config.PAPER_SETUPS {sorted(cps)}")
        p_st = getattr(SR, "PAPER_ONLY", None)
        live_days = set(config.setups_on(None)) | set(config.setups_on("2026-12-31")) | set(config.setups_on("2099-01-01"))
        for n, h in paper.items():                                                             # (c)
            if not (p_st and p_st != SR.LIVE and SR.status(n) == p_st and SR.code(n) == h[0] == PAPER_CODES.get(n)
                    and SR.is_registered(n)):
                bad.append(f"{n}: status {SR.status(n)!r} code {SR.code(n)!r}")
            if n in SR.REGISTRY or n in getattr(SR, "HISTORICAL", {}) or n in SR.MANAGEMENT:
                bad.append(f"{n} is also in another table")
            if n in config.LIVE_SETUPS or n in live_days:
                bad.append(f"{n} counted live by config.LIVE_SETUPS / setups_on")
            if SR.OTV5 not in tuple(h[1]):
                bad.append(f"{n} lineages {h[1]} lack OTV5")
            if n in rows and n in cps:                                                         # (d)
                boxes = _otv5_boxes_set(rows[n][0], "paper_only")
                if boxes != {str(cps[n][0])}:
                    bad.append(f"{n}: OTV5 boxes with {rows[n][0]} = paper_only {sorted(boxes)} != config box {cps[n][0]!r}")
        bad += [f"config.LIVE_SETUPS {n} is {SR.status(n)!r}" for n in config.LIVE_SETUPS    # (e)
                if n not in SR.REGISTRY or SR.status(n) != SR.LIVE]
        bad += [f"config.RETIRED_SETUPS {n} is {SR.status(n)!r}" for n in getattr(config, "RETIRED_SETUPS", {})
                if SR.status(n) != SR.RETIRED]
        import io                                                                              # (f)
        from contextlib import redirect_stdout
        import trade_report as TR
        buf = io.StringIO()
        with redirect_stdout(buf):
            TR.lineage_block([{"strategy": n, "_lineage": SR.OTV5} for n in sorted(paper) or ["FADE"]])
        prov = buf.getvalue()
        if "UNREGISTERED" in prov or "RETIRED" in prov or "every strategy in this window is registered" not in prov:
            bad.append(f"PROVENANCE for {sorted(paper)}: {prov!r}")
        ck("R13", not bad,
           f"PAPER {sorted(paper)} == OTV5 paper-only {sorted(o5p)} == config.PAPER_SETUPS; each decodes, status "
           f"{p_st}, never LIVE / cash; its box file matches; config's LIVE / RETIRED setups decode"
           if not bad else "; ".join(bad))
    except Exception as exc:                                   # noqa: BLE001
        ck("R13", False, f"{type(exc).__name__}: {exc}")

    if _fails:
        print(f"\nRED — {len(_fails)} check(s) failed: {' '.join(_fails)}")
        return 1
    print("\nGREEN — one registry, mirrored, and no row can pool two engines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
