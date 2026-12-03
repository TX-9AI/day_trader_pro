#!/usr/bin/env python3
"""
day_trader_pro/tools/runaway_watch.py  v1.2
v1.2  2026-11-27  dtp r593 / FLEETCUT.1 — A WATCH-LIST SYMBOL WHOSE BOX IS RETIRED READS RETIRED, NOT ON NOTICE FOREVER.
      The operator retired NVDA, AMD and META (all three on the list) with CRM and AVGO on 2026-11-27 ("I see no further
      benefit to starting those boxes") and terminates the instances; no forward trade can come, so ON NOTICE with
      "n more forward trade(s) needed" would stand on every recap for good. config.RETIRED_BOXES (box -> ET day) is
      the one declaration: scored through a day on or after the retirement, a symbol with no Runaway trade after its
      retirement day gets `retired` (the day) and the watch row reads RETIRED with the bar's last reading beside it
      ("box retired 2026-11-27; the bar read ON NOTICE, forward n 3"). `status` keeps the bar's arithmetic unchanged
      (WATCH.md stays sealed; nothing re-fits the list or moves the bar), so every page scored before the retirement
      is byte-identical. A trade dated after the retirement day means the box is not gone, and the symbol is scored
      as before. A retired equity off the list shows RETIRED in the per-equity table's watch column; its history
      stays in every figure.
v1.1  2026-11-22  dtp r578 / CAP.11 — THE WATCH MEASURES WHAT CASH WOULD HAVE DONE, WITH A NOTE BESIDE THE SEAL. OTV5 r151
      makes the daily catastrophic cap record only on a paper box (the operator, 2026-11-22: "there's no harm in letting
      paper run & we can just note if the breaker would have popped"): a paper box trades on past the would-be trip and
      tags what it opens then after_cap = 1. load() gives every row its book through review_kit.split (the one rule;
      per file) and keeps the HEADLINE rows only, so a Runaway trade cash would never have opened never counts toward
      the bar, the trend or the direction; each equity also carries `extra` (n, net of its after_cap Runaway rows) and
      the md prints one line for them when any exists (nothing otherwise, so every page before the first after_cap
      trade is byte-identical). WATCH.md stays sealed (--check-seal unchanged); the rule is recorded as a NOTE in
      NOTES.txt beside it (append-only, written before any after_cap trade exists), and render_md prints the first line
      of every note under the seal line when the file exists.
v1.0  2026-11-22  dtp r575 / RWATCH.1 — THE RUNAWAY EQUITY WATCH LIST AND ITS TREND BARS, SCORED THE ONE FROZEN WAY.
      The operator, 2026-11-22: "I would keep any poor performers on runaway on notice to potentially be cut", and "Can
      you put a trend bar for runaway on the equities to see if they are trending in the right direction or the wrong
      direction for that setup?" The list and the cut bar are FROZEN in ~/reviews/runaway_watch_20261122/WATCH.md
      (sealed 2026-11-22T18:05:32Z before the 11-23 open, sha256 in SEAL.txt beside it; WATCH_SHA below). This file only
      measures; it never re-fits the list or moves the bar:
        on notice      NVDA, AMD, META (in-sample 10-26..11-20 gross EV a trade -$86.95, -$59.54, -$32.11 at the mark;
                       net after fees -$95.90, -$61.42, -$35.03)
        RECOMMEND CUT  a watch-list symbol whose Runaway trades from 2026-11-23 on number >= CUT_MIN_N (8) AND whose net
                       EV a trade (pnl_usd - fee, at the mark, after fees) is below zero; past trades never count
        OFF THE LIST   >= 8 forward trades with net EV a trade >= 0
        ON NOTICE      fewer than 8 forward trades
      The bar is read at every scoring on all of the symbol's forward trades through the day scored. Any cut needs the
      operator's yes: the bar only triggers the recommendation. Half days are non-trading days (the operator,
      2026-11-22: "just treat them as bank holidays. No trading."): never a session; a Runaway trade dated on one would
      be a defect (OTV5 r145 opens nothing then), so it is counted and named.
      Per equity (every non-index symbol; the indexes are QQQ and SPX): n, gross, fees, net, net EV a trade, the
      cumulative net P&L by trade since 2026-10-26 with the 2026-11-23 forward marker (a text sparkline; the daily recap
      PDF draws the same series), and DIRECTION: the net EV a trade of the last DIRECTION_N (8) trades against the
      earlier ones, each with n (up = the recent trades do better; n/a below 9 trades). Report only, never a qualifier.
      Source ~/reviews/trades/<day>.csv (already mainline, OTV4TEST out), strategy RunawayContinuation, the day = the
      file's date; a blank fee is estimated with tools/review_kit.est_fee and counted. Standard library and dtp modules
      only (market_calendar, review_kit); read-only; never prints an environment, never touches a box or a bot.

Usage:
  python3 tools/runaway_watch.py [--through YYYY-MM-DD] [--trades DIR] [--json F] [--md F]
  python3 tools/runaway_watch.py --check-seal        WATCH.md against its sealed sha256 (exit 1 on a mismatch)
"""
import argparse
import csv
import glob
import hashlib
import json
import os
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import config  # noqa: E402  (v1.2: RETIRED_BOXES, the one retirement declaration)
import market_calendar  # noqa: E402
import review_kit as RK  # noqa: E402  (est_fee: one fee estimate for a blank cell)

HOME = os.path.expanduser("~")
TRADES = os.path.join(HOME, "reviews", "trades")
WATCH = os.path.join(HOME, "reviews", "runaway_watch_20261122", "WATCH.md")
WATCH_SHA = "eeb225665a2b73e8e71089c50a05c06abf56645ddfa90e9ab8aa43bdb2e6930c"
WATCH_LIST = ("NVDA", "AMD", "META")         # frozen in WATCH.md
NOTES = os.path.join(os.path.dirname(WATCH), "NOTES.txt")   # v1.1: append-only notes beside the seal (NOTE <n> (...)
INDEX = ("QQQ", "SPX")
RUNAWAY = "RunawayContinuation"
HISTORY_START = "2026-10-26"
FORWARD_START = "2026-11-23"
CUT_MIN_N = 8
DIRECTION_N = 8
OTV4TEST_SYMS = RK.OTV4TEST_SYMS             # a guard for old CSVs (mainline already dropped them)
ON_NOTICE, CUT, OFF = "ON NOTICE", "RECOMMEND CUT", "OFF THE LIST"
RETIRED = "RETIRED"                           # v1.2: the box is retired (config.RETIRED_BOXES); not a bar outcome
SPARK = "▁▂▃▄▅▆▇█"
SMALL = "the bar needs %d forward trades, and even %d trades is a small sample" % (CUT_MIN_N, CUT_MIN_N)


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def load(through, trades_dir=TRADES, extras_out=None):
    """-> (rows, est_n): every Runaway row on a non-index symbol from HISTORY_START through `through`, in (day, entry)
    order. A row: day, sym, pnl (the mark), fee, net, est (fee estimated), entry, half (dated on a half day). v1.1: the
    headline rows only (as cash would have traded); the after_cap rows go to `extras_out` (day, sym, net) when given."""
    rows, est, extras = [], 0, []
    for p in sorted(glob.glob(os.path.join(trades_dir, "20??-??-??.csv"))):
        d = os.path.basename(p)[:10]
        if not (HISTORY_START <= d <= through):
            continue
        with open(p, encoding="utf-8", newline="") as fh:
            raw = list(csv.DictReader(fh))
        for r, bk in zip(raw, RK.split(raw, modes=RK.modes_for_file(p))):              # v1.1 (CAP.11): the row's book, per the file's day
            sym = (r.get("sym") or "").upper()
            if r.get("strategy") != RUNAWAY or sym in INDEX or sym in OTV4TEST_SYMS:
                continue
            if bk != RK.HEADLINE:
                if bk == RK.AFTER_CAP and _f(r.get("pnl_usd")) is not None:
                    _fe = _f(r.get("fee"))
                    extras.append({"day": d, "sym": sym, "net": _f(r.get("pnl_usd")) - (
                        _fe if _fe is not None else RK.est_fee(sym, r.get("contracts") or 0))})
                continue
            pnl = _f(r.get("pnl_usd"))
            if pnl is None:
                continue
            fee = _f(r.get("fee"))
            e = fee is None
            if e:
                fee = RK.est_fee(sym, r.get("contracts") or 0)
                est += 1
            rows.append({"day": d, "sym": sym, "pnl": pnl, "fee": fee, "net": pnl - fee, "est": e,
                         "entry": r.get("entry_time") or "", "half": market_calendar.is_half_day(date.fromisoformat(d))})
    rows.sort(key=lambda x: (x["day"], x["entry"], x["sym"]))
    if extras_out is not None:
        extras_out.extend(extras)
    return rows, est


def agg(v):
    n = len(v)
    g = sum(x["pnl"] for x in v)
    f = sum(x["fee"] for x in v)
    return {"n": n, "gross": round(g, 2), "fees": round(f, 2), "net": round(g - f, 2),
            "ev_net": round((g - f) / n, 2) if n else None}


def direction(v):
    """-> {arrow, word, last, earlier}: the last DIRECTION_N trades' net EV against the earlier ones'."""
    if len(v) <= DIRECTION_N:
        return {"arrow": "·", "word": "n/a", "last": agg(v[-DIRECTION_N:]), "earlier": agg([]),
                "why": "n/a (n %d: needs %d+ trades for an earlier set)" % (len(v), DIRECTION_N + 1)}
    last, earlier = agg(v[-DIRECTION_N:]), agg(v[:-DIRECTION_N])
    d = last["ev_net"] - earlier["ev_net"]
    arrow, word = ("↑", "up") if d > 0 else (("↓", "down") if d < 0 else ("→", "flat"))
    return {"arrow": arrow, "word": word, "last": last, "earlier": earlier, "why": ""}


def status(fwd):
    if fwd["n"] < CUT_MIN_N:
        return ON_NOTICE
    return CUT if fwd["ev_net"] < 0 else OFF


def retired_on(sym, through, days):
    """v1.2 -> the retirement day when `sym`'s box is retired as of `through` (config.RETIRED_BOXES) and it has no
    Runaway trade dated after that day (`days`: its trade days), else None."""
    d = (getattr(config, "RETIRED_BOXES", None) or {}).get(sym)
    if not d or through < d or any(x > d for x in days):
        return None
    return d


def sparkline(series, marker):
    """A text trend bar of the cumulative net series; '|' sits before the first forward trade (index `marker`)."""
    if not series:
        return ""
    lo, hi = min(series + [0.0]), max(series + [0.0])
    span = (hi - lo) or 1.0
    ch = [SPARK[min(len(SPARK) - 1, int((v - lo) / span * (len(SPARK) - 1) + 0.5))] for v in series]
    if marker is not None:
        ch.insert(marker, "|")
    return "".join(ch)


def score(through, trades_dir=TRADES):
    xa = []
    rows, est = load(through, trades_dir, extras_out=xa)
    syms = sorted({x["sym"] for x in rows} | {x["sym"] for x in xa} | set(WATCH_LIST))
    out = {"through": through, "watch": WATCH, "watch_sha": WATCH_SHA, "watch_list": list(WATCH_LIST),
           "forward_start": FORWARD_START, "cut_min_n": CUT_MIN_N, "direction_n": DIRECTION_N,
           "basis": "the mark (pnl_usd); net = pnl_usd - fee, after fees", "fees_estimated": est,
           "forward_sessions": forward_sessions(through), "equities": {}}
    for s in syms:
        v = [x for x in rows if x["sym"] == s]
        fv = [x for x in v if x["day"] >= FORWARD_START]
        cum, c = [], 0.0
        for x in v:
            c += x["net"]
            cum.append(round(c, 2))
        mk = next((i for i, x in enumerate(v) if x["day"] >= FORWARD_START), None)
        e = dict(agg(v), forward=agg(fv), direction=direction(v), cum=cum, days=[x["day"] for x in v],
                 forward_index=mk, spark=sparkline(cum, mk), watch=s in WATCH_LIST,
                 half_day_trades=sorted({x["day"] for x in v if x["half"]}))
        ex = [x for x in xa if x["sym"] == s]
        if ex:                                       # v1.1 (CAP.11): the key exists only when there is an extra
            e["extra"] = {"n": len(ex), "net": round(sum(x["net"] for x in ex), 2)}
        if e["watch"]:
            e["status"] = status(e["forward"])
            e["forward_needed"] = max(0, CUT_MIN_N - e["forward"]["n"])
        rt = retired_on(s, through, e["days"])
        if rt:                                       # v1.2: the key exists only for a retired box
            e["retired"] = rt
        out["equities"][s] = e
    return out


def forward_sessions(through):
    """The sessions from FORWARD_START through `through` (dtp market_calendar; a half day is not a session)."""
    out, x = [], date.fromisoformat(FORWARD_START)
    end = date.fromisoformat(through)
    while x <= end:
        if market_calendar.is_trading_day(x) and not market_calendar.is_half_day(x):
            out.append(x.isoformat())
        x = date.fromordinal(x.toordinal() + 1)
    return out


def _m(x, dec=0):
    if x is None:
        return "-"
    s = "{:,.%df}" % dec
    return ("−" if x < 0 else "+" if x > 0 else "") + "$" + s.format(abs(x))


def dir_text(d):
    if d["word"] == "n/a":
        return "· " + d["why"]
    return "%s %s: last %d %s a trade vs earlier %s (n %d)" % (d["arrow"], d["word"], d["last"]["n"],
                                                               _m(d["last"]["ev_net"]), _m(d["earlier"]["ev_net"]),
                                                               d["earlier"]["n"])


def watch_rows(sc):
    """-> [(sym, forward n, forward net, forward EV, bar text, status)] for the watch list, in WATCH_LIST order."""
    out = []
    for s in WATCH_LIST:
        e = sc["equities"][s]
        f = e["forward"]
        bar = ("%d more forward trade(s) needed" % e["forward_needed"]) if f["n"] < CUT_MIN_N else (
            "EV %s %s 0 (n %d >= %d)" % (_m(f["ev_net"]), "<" if f["ev_net"] < 0 else ">=", f["n"], CUT_MIN_N))
        if e.get("retired"):                         # v1.2: no forward trade can come; the bar's last reading beside
            bar = "box retired %s; the bar read %s, forward n %d" % (e["retired"], e["status"], f["n"])
            out.append((s, f["n"], f["net"], f["ev_net"], bar, RETIRED))
            continue
        out.append((s, f["n"], f["net"], f["ev_net"], bar, e["status"]))
    return out


def render_md(sc):
    L = ["# Runaway equity watch, through %s" % sc["through"], "",
         "Frozen in %s (sha256 %s). Basis: the mark (pnl_usd), net = pnl_usd − fee, after fees. Report only: nothing "
         "here changes trading; any cut needs the operator's yes." % (sc["watch"], sc["watch_sha"][:12]), "",
         "**Cut bar:** a watch-list symbol is RECOMMENDED for cutting from Runaway when its Runaway trades from %s on "
         "number at least %d AND their net EV a trade is below zero; at %d+ with net EV >= 0 it comes OFF THE LIST; "
         "past trades never count. Forward sessions so far: %d (half days are not sessions)." % (
             sc["forward_start"], sc["cut_min_n"], sc["cut_min_n"], len(sc["forward_sessions"])), ""]
    for n in note_lines():                       # v1.1: the notes beside the seal (append-only), first line each
        L += ["Note: " + n, ""]
    L += ["## The watch list", "",
         "| symbol | forward n | forward net | forward EV a trade | against the bar | status |", "|---|---|---|---|---|---|"]
    for s, n, net, ev, bar, st in watch_rows(sc):
        L.append("| %s | %d | %s | %s | %s | **%s** |" % (s, n, _m(net) if n else "-", _m(ev), bar, st))
    if any(r[1] < CUT_MIN_N and r[5] != RETIRED for r in watch_rows(sc)):
        L += ["", "Below %d forward trades a symbol stays ON NOTICE: %s." % (CUT_MIN_N, SMALL)]
    rts = [r[0] for r in watch_rows(sc) if r[5] == RETIRED]
    if rts:                                      # v1.2: only when a watch-list box is retired
        L += ["", "RETIRED: %s - the box is retired (config.RETIRED_BOXES) and no forward trade can come, so no cut "
                  "is owed; its record stays in every figure." % ", ".join(rts)]
    L += ["", "## Every equity, Runaway since %s (the trend bar: cumulative net by trade, `|` = %s)" % (
        HISTORY_START, sc["forward_start"]), "",
        "| symbol | n | gross | fees | net | net EV a trade | direction (last %d vs earlier, n beside) | trend | watch |"
        % sc["direction_n"], "|---|---|---|---|---|---|---|---|---|"]
    for s, e in sc["equities"].items():
        L.append("| %s | %d | %s | %s | %s | %s | %s | `%s` | %s |" % (
            s, e["n"], _m(e["gross"]), _m(e["fees"]).lstrip("+"), _m(e["net"]), _m(e["ev_net"]),
            dir_text(e["direction"]), e["spark"] or "-", RETIRED if e.get("retired") else e.get("status", "-")))
    half = {s: e["half_day_trades"] for s, e in sc["equities"].items() if e["half_day_trades"]}
    xs = {s: e["extra"] for s, e in sc["equities"].items() if e.get("extra")}
    if xs:                                       # v1.1 (CAP.11): only when an after_cap Runaway trade exists
        L += ["", "Extra paper after the breaker (paper boxes trade on past the would-be cap; never in the figures "
                  "above, which are as cash would have traded): " + "; ".join(
                      "%s n=%d net %s" % (s, x["n"], _m(x["net"])) for s, x in xs.items()) + "."]
    L += ["", "Fees estimated (blank fee cells): %d." % sc["fees_estimated"]]
    if half:
        L += ["DEFECT: Runaway trades dated on a half day (OTV5 r145 opens nothing then): %s." % "; ".join(
            "%s %s" % (s, ", ".join(d)) for s, d in half.items())]
    L += ["Direction is report only, never a qualifier; with %d or fewer trades there is no earlier set (n/a)."
          % sc["direction_n"], ""]
    return "\n".join(L) + "\n"


def figures(sc):
    """Every dollar figure the scorer prints, rounded to the dollar (a commentary may quote only these)."""
    out = set()
    for e in sc["equities"].values():
        if e.get("extra"):                           # v1.1: the extras line's figure
            out.add(round(abs(e["extra"]["net"])))
        for m in (e, e["forward"], e["direction"]["last"], e["direction"]["earlier"]):
            for k in ("gross", "fees", "net", "ev_net"):
                if m.get(k) is not None:
                    out.add(round(abs(m[k])))
    return out


def note_lines(path=None):
    """v1.1: the first line of every NOTE in NOTES.txt beside WATCH.md (a line holding "NOTE <n> ("), oldest first;
    [] when there is none. A note never changes the seal or the bar's arithmetic."""
    def _is_note(ln):
        i = ln.find("NOTE ")
        while i >= 0:
            rest = ln[i + 5:]
            k = len(rest) - len(rest.lstrip("0123456789"))
            if k and rest[k:].startswith(" ("):
                return True
            i = ln.find("NOTE ", i + 1)
        return False
    try:
        with open(path or NOTES, encoding="utf-8") as fh:
            return [ln.strip() for ln in fh if _is_note(ln)]
    except OSError:
        return []


def seal_sha(path=WATCH):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(description="the Runaway equity watch list, scored as WATCH.md froze it")
    ap.add_argument("--through", default=None, help="the last day scored (default: the newest trade file)")
    ap.add_argument("--trades", default=TRADES)
    ap.add_argument("--json", default=None)
    ap.add_argument("--md", default=None)
    ap.add_argument("--check-seal", action="store_true")
    ap.add_argument("--watch", default=WATCH)
    a = ap.parse_args(argv)
    if a.check_seal:
        try:
            sha = seal_sha(a.watch)
        except OSError as e:
            print("WATCH unreadable: %s" % e)
            return 1
        ok = sha == WATCH_SHA
        print("WATCH %s (%s)" % ("SEALED" if ok else "CHANGED: sha256 %s is not the sealed %s" % (sha, WATCH_SHA),
                                 a.watch))
        return 0 if ok else 1
    through = a.through
    if not through:
        days = sorted(os.path.basename(p)[:10] for p in glob.glob(os.path.join(a.trades, "20??-??-??.csv")))
        through = days[-1] if days else FORWARD_START
    sc = score(through, a.trades)
    md = render_md(sc)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(sc, fh, indent=1, ensure_ascii=False)
    if a.md:
        with open(a.md, "w", encoding="utf-8") as fh:
            fh.write(md)
    if not a.json and not a.md:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
