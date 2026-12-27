#!/usr/bin/env python3
"""
day_trader_pro/tests/check_quote_stream.py  v1.0
v1.0  2026-12-27  dtp r632 / QSTREAM.1. 2026-12-15 16:44 ET the nightly review downloaded a quote_series partition for
      the decay replay into its WORK directory (979M) and filled control's disk (REC-20261215-4). tools/review_kit v1.10
      `quotes` streams the named contracts' quote (or greeks) series from S3 in memory, one object at a time, as CSV on
      stdout, writing nothing to disk; tools/nightly_review.prompt v1.13 sends every raw/ replay through it.
No network, no S3: the client is a fake holding five SPX quote_series objects for 2026-12-15 (key epoch-ms 09:50, 10:05,
10:20 gzipped, 10:40 and 11:10 ET) and one greeks_series object.
  Q1  rows: only the named contracts, only inside the ET window, sorted, from plain and gzipped objects; a null value is
      an empty cell; the header is osym,ts,bid,ask
  Q2  key selection: the 10:00-10:30 window reads exactly the 10:05, 10:20 and 10:40 objects (a key's epoch is its
      batch's end; the previous key's its start) - never the 09:50 or the 11:10 one
  Q3  nothing reaches disk: no open() in a write mode while it runs, the scratch cwd and TMPDIR are unchanged, and the
      streaming code names no download_file / download_fileobj / open( / tempfile
  Q4  the CLI: wrong argument count, an unknown table, a bad date or an end before the start -> rc 2 with the usage;
      a read that raises -> rc 3 "NOT READ"; an empty window -> rc 0 with the header only; the meta line on stderr says
      the bytes were streamed in memory
  Q5  --table greeks_series: osym,ts,price,iv from the greeks records
  Q6  review_kit.main routes `quotes` to it (its usage, rc 2, for a bare `quotes`; rows for a full call)
  Q7  the nightly prompt (v1.13) forbids downloading any raw/ series to disk, WORK included, names `python $K quotes`
      and the decay replay reads through it
BORN RED on e2f4716 (r628): review_kit v1.9 has no `quotes` and the prompt has no such rule.
Run:  python3 tests/check_quote_stream.py
"""
import builtins
import contextlib
import gzip
import inspect
import io
import json
import os
import sys
import tempfile
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, os.path.join(ROOT, "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)
TMP = tempfile.mkdtemp(prefix="check_quote_stream_")
os.environ["DTP_REVIEWS_DIR"] = os.path.join(TMP, "reviews")
ET = ZoneInfo("America/New_York")
DAY = "2026-12-15"
FAILS = []
A, B, OTHER = ".SPXW261215P6985", ".SPXW261215C7000", ".SPXW261215P6900"


def ck(cid, ok, why=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {cid}" + ("" if ok else f"  {why}"))
    if not ok:
        FAILS.append(cid)


def at(h, m, s=0):
    return datetime(2026, 12, 15, h, m, s, tzinfo=ET).timestamp()


def qrec(sym, ts, bid, ask):
    return json.dumps({"streamer_symbol": sym, "ts_epoch": ts, "bid_size": 3, "bid_price": bid, "ask_price": ask,
                       "ask_size": 4})


def grec(sym, ts, price, iv):
    return json.dumps({"streamer_symbol": sym, "ts_epoch": ts, "delta": -0.4, "price": price, "volatility": iv})


def key(table, ts, gz=False):
    return f"raw/{table}/dt={DAY}/sym=SPX/{int(ts * 1000)}-batch.jsonl" + (".gz" if gz else "")


class Body:
    def __init__(self, b):
        self.b = b

    def read(self):
        return self.b


class FakeS3:
    def __init__(self, objs, fail=False):
        self.objs, self.fail, self.got = objs, fail, []

    def get_paginator(self, name):
        assert name == "list_objects_v2"
        s3 = self

        class P:
            def paginate(self, Bucket, Prefix):
                if s3.fail:
                    raise RuntimeError("AccessDenied")
                ks = sorted(k for k in s3.objs if k.startswith(Prefix))
                yield {"Contents": [{"Key": k, "Size": len(s3.objs[k])} for k in ks[:2]]}
                yield {"Contents": [{"Key": k, "Size": len(s3.objs[k])} for k in ks[2:]]}
        return P()

    def get_object(self, Bucket, Key):
        self.got.append(Key)
        return {"Body": Body(self.objs[Key])}


def objects():
    q = "quote_series"
    o = {
        key(q, at(9, 50)): "\n".join([qrec(A, at(9, 45), 1.0, 1.1), qrec(A, at(9, 50), 1.2, 1.3)]).encode(),
        key(q, at(10, 5)): "\n".join([qrec(A, at(9, 59, 59), 9.0, 9.1), qrec(A, at(10, 1), 2.0, 2.2),
                                       qrec(OTHER, at(10, 2), 7.0, 7.5), qrec(B, at(10, 3), 3.0, 3.3)]).encode(),
        key(q, at(10, 20), gz=True): gzip.compress("\n".join([qrec(A, at(10, 15), 2.5, 2.6),
                                                              qrec(B, at(10, 16), None, 3.9)]).encode()),
        key(q, at(10, 40)): "\n".join([qrec(A, at(10, 29), 2.7, 2.8), qrec(A, at(10, 35), 5.0, 5.1)]).encode(),
        key(q, at(11, 10)): qrec(A, at(10, 50), 6.0, 6.1).encode(),
        key("greeks_series", at(10, 10)): "\n".join([grec(A, at(10, 4), 2.1, 0.21), grec(OTHER, at(10, 4), 7.2, 0.3)]).encode(),
    }
    return o


def run(K, args, s3=None, **kw):
    out, err = io.StringIO(), io.StringIO()
    rc = K.cmd_quotes(args, s3=s3, bucket="bkt", prefix="raw", out=out, err=err)
    return rc, out.getvalue(), err.getvalue()


def main():
    import review_kit as K
    if not hasattr(K, "cmd_quotes"):
        print("  FAIL  Q1..Q7  review_kit has no `quotes` (cmd_quotes)")
        print("\nRED — 7 failed: Q1 Q2 Q3 Q4 Q5 Q6 Q7")
        return 1
    full = [DAY, "SPX", f"{A},{B}", "10:00", "10:30"]

    # Q1 / Q2 / Q3 in one run, under a write-trap
    s3 = FakeS3(objects())
    writes = []
    real_open = builtins.open

    def trap(f, mode="r", *a, **k):
        if any(c in str(mode) for c in "wax+"):
            writes.append((f, mode))
        return real_open(f, mode, *a, **k)
    scratch = os.path.join(TMP, "cwd")
    os.makedirs(scratch)
    tdir = tempfile.gettempdir()
    before_t = set(os.listdir(tdir))
    cwd0 = os.getcwd()
    os.chdir(scratch)
    builtins.open = trap
    try:
        rc, out, err = run(K, full, s3)
    finally:
        builtins.open = real_open
        os.chdir(cwd0)
    lines = out.strip().splitlines()
    want = ["osym,ts,bid,ask",
            f"{A},{at(10, 1):.3f},2.0,2.2", f"{A},{at(10, 15):.3f},2.5,2.6", f"{A},{at(10, 29):.3f},2.7,2.8",
            f"{B},{at(10, 3):.3f},3.0,3.3", f"{B},{at(10, 16):.3f},,3.9"]
    ck("Q1", rc == 0 and lines == want, "rc %s lines %r" % (rc, lines))
    want_keys = [key("quote_series", at(10, 5)), key("quote_series", at(10, 20), gz=True),
                 key("quote_series", at(10, 40))]
    ck("Q2", sorted(s3.got) == sorted(want_keys), "read %r" % s3.got)
    src = inspect.getsource(K.qs_stream) + inspect.getsource(K.cmd_quotes) + inspect.getsource(K.qs_select)
    bad = [w for w in ("download_file", "download_fileobj", "open(", "tempfile", "WORK") if w in src]
    ck("Q3", not writes and os.listdir(scratch) == [] and set(os.listdir(tdir)) - before_t <= {os.path.basename(TMP)}
       and not bad and "streamed in memory" in err,
       "writes %r cwd %r new tmp %r source names %r err %r" % (writes, os.listdir(scratch),
                                                               set(os.listdir(tdir)) - before_t, bad, err[-120:]))

    # Q4
    r_args = run(K, [DAY, "SPX", A, "10:00"], FakeS3(objects()))
    r_tab = run(K, full + ["--table", "trades"], FakeS3(objects()))
    r_date = run(K, ["2026-13-40", "SPX", A, "10:00", "10:30"], FakeS3(objects()))
    r_rev = run(K, [DAY, "SPX", A, "10:30", "10:00"], FakeS3(objects()))
    r_fail = run(K, full, FakeS3(objects(), fail=True))
    r_empty = run(K, [DAY, "SPX", A, "12:00", "12:30"], FakeS3(objects()))
    ok4 = (all(r[0] == 2 and "usage: review_kit.py quotes" in r[2] for r in (r_args, r_tab, r_date, r_rev))
           and r_fail[0] == 3 and "NOT READ" in r_fail[2] and r_empty[0] == 0
           and r_empty[1].strip() == "osym,ts,bid,ask")
    ck("Q4", ok4, "rcs %r fail %r empty %r" % ([r[0] for r in (r_args, r_tab, r_date, r_rev)], r_fail[:1] + (r_fail[2][-80:],),
                                              r_empty[:2]))

    # Q5
    rc5, out5, _e5 = run(K, [DAY, "SPX", A, "10:00", "10:30", "--table", "greeks_series"], FakeS3(objects()))
    ck("Q5", rc5 == 0 and out5.strip().splitlines() == ["osym,ts,price,iv", f"{A},{at(10, 4):.3f},2.1,0.21"],
       "rc %s %r" % (rc5, out5))

    # Q6
    e6 = io.StringIO()
    o6 = io.StringIO()
    with contextlib.redirect_stderr(e6), contextlib.redirect_stdout(o6):
        rc6 = K.main(["quotes"])
    real = K.cmd_quotes
    seen = []
    K.cmd_quotes = lambda rest, **kw: (seen.append(list(rest)), 0)[1]
    try:
        rc6b = K.main(["quotes"] + full)
    finally:
        K.cmd_quotes = real
    ck("Q6", rc6 == 2 and "usage: review_kit.py quotes" in e6.getvalue() and rc6b == 0 and seen == [full],
       "rc %s err %r routed %r" % (rc6, e6.getvalue()[-100:], seen))

    # Q7
    pr = " ".join(real_open(os.path.join(ROOT, "tools", "nightly_review.prompt"), encoding="utf-8").read().split())
    ck("Q7", "NEVER DOWNLOAD A WAREHOUSE SERIES TO DISK, WORK INCLUDED" in pr
       and "raw/quote_series, raw/greeks_series and any other raw/ object are read in memory only" in pr
       and "python $K quotes DAY SYM OSYM[,OSYM..] HH:MM HH:MM" in pr
       and "read with `python $K quotes ...`, streamed in memory, never downloaded" in pr
       and "nightly_review.prompt v1.13" in pr, "the prompt's rule is missing")

    if FAILS:
        print("\nRED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
        return 1
    print("\nGREEN — quote and greeks series are streamed in memory by review_kit quotes (only the named contracts in the "
          "window, only the objects that can hold it), nothing reaches disk, and the nightly prompt sends every raw/ "
          "replay through it (Q1-Q7)")
    return 0


if __name__ == "__main__":
    try:
        rc = main()
    except Exception as exc:                                   # noqa: BLE001
        print(f"\nRED — the gate could not run: {type(exc).__name__}: {exc}")
        rc = 1
    import shutil
    shutil.rmtree(TMP, ignore_errors=True)
    sys.exit(rc)
