#!/usr/bin/env python3
"""
day_trader_pro/tools/fade_view.py  v1.1  -  what the daily brief says about FADE, the paper-only 15:45 trend fade.
v1.1  2027-01-01  dtp r641 / BRIEF.15 (REC-20261231-2) — EACH FADE PAPER TRADE CARRIES ONE TAKE / PASS VERDICT PER L-143f
      GATE CANDIDATE. The operator, 2026-12-31: "That would be fine, same as how we selected c5" — a verdict per trade per
      candidate so he can eyeball the filters while FADE paper trades from 2027-01-04. The rules are the frozen L-143f
      FORWARD_PREREG's "Gates graded" rows (skip side; thresholds from the frozen ../thresholds.json, never re-fit):
      PI2 RV_OVER_IV skip when rv_iv >= 1.0; PI1 GAP_FILLED skip when gap_fill >= 0.999; G7 PB_O skip when
      PB_O >= 0.7338824903664034 (the prereg prints it 0.7339). PASS = the gate would skip the trade, TAKE = it would
      keep it. Each reads the 15:45 gate record's own field (the trade's notes gate, else the DECISION line's), never a
      recomputation; a missing / null / non-numeric / non-finite field is "n/a (missing <field>)", never guessed (the
      prereg: a session lacking a required field is SKIP with the field named). NEW CANDIDATES, verdicts(g),
      verdict_lines(g); marker_text adds one line per candidate under the gate line; status_line adds them to a booked
      trade's sentence. Only the day's trade(s): a day with no trade row (DECLINE, NO PLAN, a TAKE with no row, a half
      day) shows no verdict, and NOTHING here counts, totals or scores them across days (L-143f is a sealed forward
      test read once at n >= 40 or 2027-03-05; until then CONTROL is blind).
v1.0  2026-12-30  dtp r640 / BRIEF.14 (control's half of OTV5 r246 FADE.3) — NEW. The operator, 2026-12-30: FADE is
      paper-traded on the SPX box (box flag fade = paper_only) and he will switch it live after watching a few days of it
      in the daily recap charts; he wants to see the mechanics. Every full session at 15:45 ET: SPX's 15:44 1m close vs
      the prior session's close; up -> a PUT debit spread, down -> a CALL debit spread, 15 wide, long = the nearest $5
      strike, 0DTE SPXW, 1 spread, held to cash settlement at 16:00. OTV5 writes ONE closed trades row a FADE day
      (trade_id FADE-<yyyymmdd>-SPX, strategy FADE, paper_trade 1, long_strike / short_strike, entry_premium = the
      debit, exit_premium = the settlement payoff, notes "... | PUT 6900/6885 debit 4.30 (long ask .. - short bid ..
      at 15:45:00) | settle official 6890.12 payoff 9.88[ | gate {json}[ | settle_rec {json}]]") and, every decided day, ONE bot.log line
      "[fade] DECISION <day> TAKE PUT|CALL <K>/<Ks> debit <x> spx1544 <x> prior <x>[ gate={json}]" or
      "[fade] DECISION <day> DECLINE|NO PLAN <why>[ gate={json}]"; a TAKE the paper fill refused logs
      "[fade] <day> NOT FILLED (<detail>) - no trade today"; a 13:00 half day writes nothing.
      This module (stdlib only, no plotting) turns those into the brief's text: the chart marker's label
      (marker_text: PAPER, the side and both strikes, the debit, SPX 15:44 vs the prior close, the 16:00 settlement
      and the P&L, and the 15:45 gate features of L-143f: gap, snap-back, gap fill, rv vs implied vol, %B, debit), the
      trade-table row (table_row, labelled PAPER, never re-sized as cash) and the day's status line (status_line:
      what FADE did, or why it did not trade: the DECISION line's DECLINE / NO PLAN reason, a TAKE with no row, the
      half day, or "no FADE decision line in the day's log"). The bot-log lines are read from the box's full-day
      journal copied at the close (eod_conductor_v2 v2.22, <botlogs>/<day>/SPX.journal.gz), else its bot.log extract
      (<day>/SPX.txt). Read only; never raises.
"""
from __future__ import annotations

import gzip
import json
import os
import re

FADE = "FADE"
BOTLOG_DIR = os.path.expanduser("~/reviews/daily_brief/botlogs")
MSG = re.compile(r"(\[fade\] .*)$")
DECISION = re.compile(r"^\[fade\] DECISION (\d{4}-\d\d-\d\d) (TAKE|DECLINE|NO PLAN)\b ?(.*)$")
TAKE_BODY = re.compile(r"^(PUT|CALL) ([\d.]+)/([\d.]+) debit ([\d.]+) spx1544 ([\d.]+) prior ([\d.]+)")
NOT_FILLED = re.compile(r"^\[fade\] (\d{4}-\d\d-\d\d) NOT FILLED \((.*)\)")
WAITING = re.compile(r"^\[fade\] (\d{4}-\d\d-\d\d) waiting to settle: (.*)$")
NOTES_TRADE = re.compile(r"\b(PUT|CALL) ([\d.]+)/([\d.]+) debit ([\d.]+)")
NOTES_SETTLE = re.compile(r"\bsettle (\w+) ([\d.]+) payoff ([\d.]+)")


def money(x, sign=True, dec=2):
    """daily_brief.money's format (the true minus sign)."""
    if x is None:
        return "n/a"
    s = f"{abs(x):,.{dec}f}"
    if not sign or round(x, dec) == 0:
        return f"${s}"
    return f"{'+' if x > 0 else '−'}${s}"


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _k(x):
    v = _f(x)
    return "?" if v is None else f"{v:g}"


def json_after(text, tags):
    """-> (the text before the first of `tags`, the dict decoded right after it) or (text, None). JSON is decoded in
    place (raw_decode), so a later group (" | settle_rec {...}") never breaks it; an unreadable one is None."""
    t = str(text or "")
    hits = [(t.find(tag), tag) for tag in tags if t.find(tag) >= 0]
    if not hits:
        return t.strip(), None
    i, tag = min(hits)
    try:
        g, _end = json.JSONDecoder().raw_decode(t, i + len(tag.rstrip("{")))
    except ValueError:
        g = None
    return t[:i].rstrip(" |").strip(), g if isinstance(g, dict) else None


def split_gate(text):
    """'<body> gate={json}' (the DECISION line) or '<body> | gate {json}[ | settle_rec {json}]' (the notes) ->
    (body, gate dict | None)."""
    return json_after(text, ("gate={", "gate {"))


def parse_decision(msg):
    """'[fade] DECISION ...' -> {day, verdict, why, side, k, ks, debit, spx1544, prior, gate} or None."""
    m = DECISION.match(str(msg or "").strip())
    if not m:
        return None
    body, gate = split_gate(m.group(3))
    d = {"day": m.group(1), "verdict": m.group(2), "why": body, "gate": gate}
    if d["verdict"] == "TAKE":
        t = TAKE_BODY.match(body)
        if t:
            d.update(side=t.group(1), k=float(t.group(2)), ks=float(t.group(3)), debit=float(t.group(4)),
                     spx1544=float(t.group(5)), prior=float(t.group(6)), why="")
    return d


def parse_notes(notes):
    """A FADE row's notes -> {side, k, ks, debit, settle_src, settle, payoff, gate} (missing keys absent)."""
    out = {}
    body, gate = split_gate(notes)
    m = NOTES_TRADE.search(body)
    if m:
        out.update(side=m.group(1), k=float(m.group(2)), ks=float(m.group(3)), debit=float(m.group(4)))
    m = NOTES_SETTLE.search(body)
    if m:
        out.update(settle_src=m.group(1), settle=float(m.group(2)), payoff=float(m.group(3)))
    out["gate"] = gate
    _b, out["settle_rec"] = json_after(notes, (" | settle_rec ",))     # OTV5 r246: split on " | settle_rec " exactly
    return out


def read_lines(day, sym="SPX", base=None):
    """-> ([the day's "[fade] ..." messages], source) from <base>/<day>/<SYM>.journal.gz, else <SYM>.txt (the
    extract). source names the file read, or says why none was ("no journal copy ..."). Only lines naming `day`."""
    d = os.path.join(base or BOTLOG_DIR, day)
    tried = []
    for fn, opener in ((f"{sym}.journal.gz", lambda p: gzip.open(p, "rt", encoding="utf-8", errors="replace")),
                       (f"{sym}.txt", lambda p: open(p, encoding="utf-8", errors="replace"))):
        p = os.path.join(d, fn)
        if not os.path.exists(p):
            tried.append(f"no {fn}")
            continue
        out = []
        try:
            with opener(p) as fh:
                for raw in fh:
                    if "[fade] " not in raw:
                        continue
                    m = MSG.search(raw.rstrip("\n"))
                    if m and day in m.group(1):
                        out.append(m.group(1))
        except (OSError, EOFError, ValueError) as exc:
            tried.append(f"{fn} unreadable ({type(exc).__name__})")
            continue
        if out or fn.endswith(".journal.gz"):
            return out, fn
        tried.append(f"{fn} has no [fade] line")
    return [], "; ".join(tried)


def decision_of(lines, day):
    """The day's last DECISION line, parsed, or None."""
    got = None
    for ln in lines:
        d = parse_decision(ln)
        if d and d["day"] == day:
            got = d
    return got


def _num(g, key, fmt, signed=False):
    v = _f((g or {}).get(key))
    if v is None:
        return "n/a"
    s = format(v, fmt)
    return ("+" + s if signed and v > 0 else s).replace("-", "−")


def _val(g, key):
    """A gate value as text: a number to 2 places, a string as is, None / missing n/a."""
    v = (g or {}).get(key)
    if v is None or v == "":
        return "n/a"
    f = _f(v)
    return (f"{f:.2f}".replace("-", "−")) if f is not None and not isinstance(v, bool) else str(v)


def gate_line(g):
    """The L-143f gate features recorded at 15:45 (FORWARD_PREREG "Daily FADE record fields"), one line: gap (gap_pts,
    gap_go), the snap-back (snap_pts, snap_sig), the gap fill (gap_fill x 100), realized vs implied vol (rv, iv_em,
    rv_iv), %B (PB_O) and the debit (debit, debit_pct x 100). A missing value prints n/a; no gate: says so."""
    if not isinstance(g, dict):
        return "gate features: not recorded"
    gf = _f(g.get("gap_fill"))
    dp = _f(g.get("debit_pct"))
    return (f"gap {_num(g, 'gap_pts', '.1f', True)} (go {_val(g, 'gap_go')}) · "
            f"snap {_num(g, 'snap_pts', '.1f', True)} ({_num(g, 'snap_sig', '.2f')}σ) · "
            f"gap fill {'n/a' if gf is None else format(100 * gf, '.0f') + '%'} · "
            f"rv {_num(g, 'rv', '.3f')} vs IV {_num(g, 'iv_em', '.3f')} (rv/iv {_num(g, 'rv_iv', '.2f')}) · "
            f"%B {_num(g, 'PB_O', '.2f')} · debit {_num(g, 'debit', '.2f')} "
            f"({'n/a' if dp is None else format(100 * dp, '.0f') + '%'} of width)").replace("−n/a", "n/a")


# v1.1 (BRIEF.15): the L-143f FORWARD_PREREG "Gates graded" candidates the operator follows, in his order:
# (id, label, the gate record's field, skip when field >= this frozen threshold, the threshold as the prereg prints it)
CANDIDATES = (
    ("PI2", "RV≥IV", "rv_iv", 1.0, "1.0"),
    ("PI1", "gap filled", "gap_fill", 0.999, "0.999"),
    ("G7", "%B", "PB_O", 0.7338824903664034, "0.7339"),
)


def _finite(v):
    """A gate field as a finite float, or None (missing, null, "", a bool, text, NaN or inf: the field is missing)."""
    if v is None or isinstance(v, bool):
        return None
    x = _f(v)
    if x is None or x != x or x in (float("inf"), float("-inf")):
        return None
    return x


def verdicts(g):
    """-> [(id, label, field, verdict, value, threshold text)] for one trade's 15:45 gate record, one per candidate:
    verdict "PASS" when value >= threshold (the gate would skip it), "TAKE" when below, None when the field is missing
    (value None). Nothing is counted or kept."""
    g = g if isinstance(g, dict) else {}
    out = []
    for cid, label, field, thr, shown in CANDIDATES:
        v = _finite(g.get(field))
        out.append((cid, label, field, None if v is None else ("PASS" if v >= thr else "TAKE"), v, shown))
    return out


def verdict_lines(g):
    """One text line per candidate: 'L-143f PI2 RV≥IV: PASS (skip) · rv_iv 1.109 ≥ 1.0', '... TAKE · gap_fill 0.62 <
    0.999', or '... n/a (missing PB_O)'."""
    out = []
    for (cid, label, field, vd, v, shown), (_c, _l, _f_, thr, _s) in zip(verdicts(g), CANDIDATES):
        head = f"L-143f {cid} {label}: "
        dp = len(shown.split(".")[1]) if "." in shown else 0
        if v is not None and float(shown) != thr and round(v, dp) == float(shown):
            shown = format(thr, ".7g")          # a value that rounds to the printed 0.7339: print the frozen cut
        if vd is None:
            out.append(head + f"n/a (missing {field})")
        else:
            out.append(head + ("PASS (skip)" if vd == "PASS" else "TAKE")
                       + f" · {field} {format(v, '.6g').replace('-', '−')} {'≥' if vd == 'PASS' else '<'} {shown}")
    return out


def facts_of(row, dec):
    """One FADE trade's facts from its row (the truth) and the DECISION line (prior close, gate when the notes lack it)."""
    n = parse_notes(row.get("notes"))
    side = n.get("side") or (dec or {}).get("side") or str(row.get("option_side") or "").upper() or "?"
    k = n.get("k", _f(row.get("long_strike")) if row.get("long_strike") not in (None, "") else _f(row.get("strike")))
    ks = n.get("ks", _f(row.get("short_strike")))
    debit = _f(row.get("entry_premium"))
    debit = n.get("debit") if debit is None else debit
    payoff = _f(row.get("exit_premium"))
    payoff = n.get("payoff") if payoff is None else payoff
    spx = _f(row.get("underlying_entry"))
    spx = (dec or {}).get("spx1544") if spx is None else spx
    gate = n.get("gate") or (dec or {}).get("gate") or {}
    prior = (dec or {}).get("prior")
    prior = _f(gate.get("prior_close")) if prior is None else prior          # the prereg record carries it too
    spx = _f(gate.get("spx1544")) if spx is None else spx
    pnl = _f(row.get("pnl_usd"))
    return {"side": side, "k": k, "ks": ks, "debit": debit, "payoff": payoff, "spx1544": spx, "prior": prior,
            "settle": n.get("settle"), "settle_src": n.get("settle_src") or str(row.get("exit_reason") or "")
            .replace("fade_settled_", "") or None, "pnl": pnl, "gate": n.get("gate") or (dec or {}).get("gate"),
            "contracts": row.get("contracts"), "settle_rec": n.get("settle_rec"),
            "width": _f(row.get("spread_width")) or (abs(k - ks) if k is not None and ks is not None else None)}


def _vs(spx, prior):
    if spx is None:
        return "SPX 15:44 n/a"
    if prior is None:
        return f"SPX 15:44 {spx:,.2f} vs prior close n/a (no DECISION line)"
    d = spx - prior
    return f"SPX 15:44 {spx:,.2f} vs prior close {prior:,.2f} ({('+' if d > 0 else '') + format(d, ',.2f')})".replace(
        "(-", "(−")


def _src(s):
    return {"official": "official close", "spx1559": "SPX 15:59 1m close"}.get(s or "", s or "n/a")


def marker_text(row, dec=None):
    """The SPX chart's FADE label: PAPER, side + both strikes, debit, SPX vs prior close, settlement + P&L, gate."""
    f = facts_of(row, dec)
    st = f"{f['settle']:,.2f}" if f["settle"] is not None else "n/a"
    pay = f"{f['payoff']:.2f}" if f["payoff"] is not None else "n/a"
    deb = f"{f['debit']:.2f}" if f["debit"] is not None else "n/a"
    odds = (f" = {100 * f['debit'] / f['width']:.0f}% of width (implied odds)"
            if f["debit"] is not None and f["width"] else "")
    return "\n".join([
        "FADE · PAPER (15:45 → 16:00 settle)",
        f"{f['side']} spread {_k(f['k'])}/{_k(f['ks'])} · debit {deb}{odds}",
        _vs(f["spx1544"], f["prior"]),
        f"16:00 settle {st} ({_src(f['settle_src'])}) · payoff {pay} · P&L {money(f['pnl'])} PAPER",
        gate_line(f["gate"])] + verdict_lines(f["gate"]))            # v1.1: this trade's verdict per L-143f candidate


def table_row(row, n, fee):
    """The FADE trade-table row (daily_brief.trade_table's columns), labelled PAPER."""
    f = facts_of(row, None)
    pnl = f["pnl"]
    return [str(n), "FADE (PAPER)", f"{f['side']} spread {_k(f['k'])}/{_k(f['ks'])} 0DTE", str(row.get("contracts")),
            f"15:45:00 @ {f['debit']:.2f} debit" if f["debit"] is not None else "15:45:00",
            f"16:00:00 @ {f['payoff']:.2f} settle" if f["payoff"] is not None else "open",
            str(row.get("exit_reason") or ""), money(pnl), money(fee, sign=False),
            money(pnl - fee if (pnl is not None and fee is not None) else None)]


def status_line(day, rows, lines, src, half):
    """The day's one FADE line: the trade, or why there was none."""
    head = "FADE (PAPER, SPX 15:45 trend fade): "
    if half:
        return head + "half day: FADE does not trade (13:00 ET close)."
    dec = decision_of(lines, day)
    if rows:
        out = []
        for r in rows:
            f = facts_of(r, dec)
            out.append(f"{f['side']} spread {_k(f['k'])}/{_k(f['ks'])} bought at {f['debit']:.2f} debit at 15:45; "
                       f"{_vs(f['spx1544'], f['prior'])}; settled at {f['settle']:,.2f} ({_src(f['settle_src'])}) "
                       f"→ payoff {f['payoff']:.2f}, P&L {money(f['pnl'])} (paper, never in the cash figures). "
                       f"Gate at 15:44: {gate_line(f['gate'])}. This trade: {'; '.join(verdict_lines(f['gate']))}."
                       if f["debit"] is not None and f["settle"] is not None and f["payoff"] is not None else
                       f"trade {r.get('trade_id')} booked, P&L {money(f['pnl'])} (paper); its notes could not be read.")
        return head + " ".join(out)
    if dec is None:
        return head + f"no trade — no FADE decision line in the day's log ({src})."
    gl = f" Gate at 15:44: {gate_line(dec['gate'])}." if dec.get("gate") else ""
    if dec["verdict"] == "TAKE":
        nf = [m for m in (NOT_FILLED.match(x) for x in lines) if m and m.group(1) == day]
        wt = [m for m in (WAITING.match(x) for x in lines) if m and m.group(1) == day]
        what = (f"TAKE {dec.get('side', '?')} {_k(dec.get('k'))}/{_k(dec.get('ks'))} debit "
                f"{dec['debit']:.2f}" if dec.get("debit") is not None else "TAKE " + dec["why"])
        why = (f"the paper fill refused it ({nf[-1].group(2)})" if nf else
               f"it was not settled ({wt[-1].group(2)})" if wt else "no FADE trade row reached the warehouse")
        return head + f"no trade booked — the 15:45 decision was {what}, but {why}.{gl}"
    return head + f"no trade — {dec['verdict']}: {dec['why'] or 'no reason given'} (the bot's 15:45 decision).{gl}"


def fade_day(day, rows, on, half, base=None, sym="SPX"):
    """-> None when FADE is not on that day and booked nothing (an older day reads as before), else {"sym", "rows",
    "decision", "status", "source"}."""
    rows = [r for r in (rows or []) if r.get("strategy") == FADE]
    if not on and not rows:
        return None
    lines, src = ([], "half day") if half else read_lines(day, sym, base)
    dec = decision_of(lines, day)
    return {"sym": sym, "rows": rows, "decision": dec, "lines": lines, "source": src,
            "status": status_line(day, rows, lines, src, half)}
