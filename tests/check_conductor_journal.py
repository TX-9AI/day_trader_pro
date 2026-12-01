#!/usr/bin/env python3
"""
day_trader_pro/tests/check_conductor_journal.py — v1.0
v1.0  2026-12-01  dtp r591 / JOURNAL.1 — new. eod_conductor_v2 v2.22 copies each box's FULL-DAY optionsbot journal to
      control (~/reviews/daily_brief/botlogs/<day>/<SYM>.journal.gz, REC-20261130-6) and the feed unit's journal
      (candle-feed) +- FEED_PAD_S around every BLIND alert / RESTART_FEED action (the cash-readiness row of 2026-11-30:
      GOOGL's 09:32-09:35 blind showed only symptoms), backfills a missed day, prunes past JOURNAL_KEEP_DAYS and skips
      on a full disk. Nothing here touches a box: the box commands run under bash on a fake HOME with a fake journalctl
      first on PATH, and ssh_map is a local stand-in.

  J1  journal_cmd parses as bash and, run against a fake journalctl, asks `-u optionsbot` for exactly the ET day by
      epoch (--since @<ET midnight> --until @<next ET midnight - 1>, TZ America/New_York), returns the day's lines
      gzipped and base64 between the two marker lines, redacted (a token and a Bearer value), and writes nothing on
      the box (the fake HOME is unchanged)
  J2  bounded: the gzip is cut at JOURNAL_MAX_GZ_BYTES on the box (status truncated, the readable part still scanned);
      journalctl carries its own timeout (JOURNAL_REMOTE_S) and the ssh budget is JOURNAL_BOX_S; the cap keeps
      control's memory small (<= 16 MiB a box)
  J3  copy_journal_day writes <SYM>.journal.gz (gunzips to the day's lines) and one manifest row (ok, lines, bytes,
      sha256); an unanswered box is NOT READ with no .gz; no new *.txt (the readers glob <day>/*.txt) and an existing
      extract is untouched
  J4  the feed windows: the box's BLIND alert and RESTART_FEED action from control's inbox and the journal's own
      "BOT IS BLIND" line merge into one window FEED_PAD_S either side; the feed command asks `-u candle-feed` with
      those epochs; <SYM>.feed.log names the events; another box's alerts, a SIGHT line and a quiet box ask nothing
  J5  the backfill: trading days of the last JOURNAL_BACKFILL_DAYS with no .journal.gz, oldest first, at most
      JOURNAL_BACKFILL_MAX, weekends and holidays (Thanksgiving 11-26) skipped, a half day kept, a copied day never re-asked; copy_journals copies the day
      first, then the backfill
  J6  the prune: .journal.gz and .feed.log more than JOURNAL_KEEP_DAYS (>= 90) days old are removed; the 90-day-old
      ones, the extracts and the manifests stay
  J7  a full control disk (under JOURNAL_MIN_FREE_BYTES) skips the copy with a SKIPPED manifest row and no ssh
  J8  a retired box (NVDA AMD META CRM AVGO, and config.RETIRED_BOXES when it exists) is never asked
  J9  copy_botlogs: the extract first, then the journals, in the same daemon thread (the takedown's BOTLOG_JOIN_S
      join is unchanged); journals=False copies only the extract; a dry run copies nothing; the real FEED_UNIT is the
      unit OTV5 installs and alert_triage restarts
  J10 read only and no secret: the commands read journalctl only (no printenv, env, /proc, .env, systemctl show/cat,
      /etc/systemd, Environment, no file redirect on the box); daily_recap.botlog_summary and review_kit.box_modes read
      the same folder with the new files in it and see the same boxes
BORN RED on d615204 (r590): eod_conductor_v2 v2.21 has no journal_cmd / copy_journals.

Run:  python3 tests/check_conductor_journal.py
"""
import base64
import gzip
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
FAILS, RAN = [], []
QUIET = ("QQQ", "SOFI")      # boxes whose fake journal has no BOT IS BLIND line
ALL = ("J1", "J2", "J3", "J4", "J5", "J6", "J7", "J8", "J9", "J10")
DAY = "2026-11-30"
T0 = 1796014800          # 2026-11-30 00:00 ET
BLIND_TS = 1796049244.08      # GOOGL's BOT IS BLIND 09:34:04 ET (control inbox 2026-11-30)
RESTART_TS = 1796049354.863   # control's RESTART_FEED done 09:35:54 ET

FAKE_JCTL = r"""#!/bin/bash
echo "$*" >> "$FAKE_ARGS"
case " $* " in
  *" -u optionsbot "*) cat "$FAKE_BOT" ;;
  *" -u candle-feed "*) cat "$FAKE_FEED" ;;
esac
"""

BOT = ("2026-11-30T09:15:02-0500 ip-1 python[11]: 2026-11-30 14:15:02 [INFO ] __main__: Service mode: PAPER | GOOGL\n"
       "2026-11-30T09:31:00-0500 ip-1 python[11]: [INFO ] plan: an ordinary INFO line refresh_token=abc123secret\n"
       "2026-11-30T09:34:04-0500 ip-1 python[11]: [WARNING] alerts: ALERT: BOT IS BLIND | GOOGL | BARS_STALE\n"
       "2026-11-30T09:35:00-0500 ip-1 python[11]: [INFO ] auth: header Bearer xyz.789\n")
FEED = "2026-11-30T09:33:10-0500 ip-1 python[12]: dxlink: keepalive missed, reconnecting\n"


def ck(n, ok, msg=""):
    RAN.append(n)
    print(f"  {n:<3} {'PASS' if ok else 'FAIL'}  {msg if not ok else ''}")
    if not ok:
        FAILS.append(n)


def main():
    try:
        import eod_conductor_v2 as C
        C.journal_cmd, C.feed_cmd, C.copy_journals, C.copy_journal_day, C.prune_journals  # noqa: B018
    except (ImportError, AttributeError) as e:
        for n in ALL:
            ck(n, False, f"eod_conductor_v2 has no journal copy ({e})")
        print("\nRED — " + ", ".join(FAILS))
        return 1
    tmp = tempfile.mkdtemp(prefix="ckjn_")
    try:
        fb = os.path.join(tmp, "bin")
        os.makedirs(fb)
        open(os.path.join(fb, "journalctl"), "w").write(FAKE_JCTL)
        os.chmod(os.path.join(fb, "journalctl"), 0o755)
        home = os.path.join(tmp, "boxhome")
        os.makedirs(os.path.join(home, "options-trader"))
        args = os.path.join(tmp, "args.txt")
        bot, feed = os.path.join(tmp, "bot.j"), os.path.join(tmp, "feed.j")
        open(bot, "w").write(BOT)
        open(feed, "w").write(FEED)
        env = {"HOME": home, "PATH": fb + ":/usr/bin:/bin", "FAKE_ARGS": args, "FAKE_BOT": bot, "FAKE_FEED": feed}
        calls = []

        def local_map(targets, command, timeout=None, **_k):
            out = {}
            for key, _ip in targets:
                calls.append((key, command, timeout))
                if key == "DEAD":
                    out[key] = (255, "", "ssh: connect timed out")
                    continue
                e = dict(env, FAKE_BOT=quiet) if key in QUIET else env
                r = subprocess.run(["bash", "-c", command], capture_output=True, text=True, timeout=60, env=e)
                out[key] = (r.returncode, r.stdout, r.stderr)
            return out
        C.ssh_util.ssh_map = local_map
        quiet = os.path.join(tmp, "quiet.j")
        open(quiet, "w").write(BOT.replace("BOT IS BLIND", "bot sees") + "2026-11-30T15:59:00-0500 ip-1 x: done\n")

        # J1
        cmd = C.journal_cmd(DAY)
        before = sorted(os.walk(home))
        r = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=60, env=env)
        m = C._JOURNAL_RX.search(r.stdout)
        txt = gzip.decompress(base64.b64decode(m.group(1))).decode() if m else ""
        a = open(args).read()
        ck("J1", subprocess.run(["bash", "-n", "-c", cmd]).returncode == 0 and r.returncode == 0 and m is not None
           and "-u optionsbot" in a and f"--since @{T0} " in a and f"--until @{T0 + 86400 - 1} " in a
           and "TZ=America/New_York" in cmd and "Service mode: PAPER | GOOGL" in txt and "BOT IS BLIND" in txt
           and "abc123secret" not in txt and "xyz.789" not in txt and "refresh_token=[REDACTED]" in txt
           and "Bearer [REDACTED]" in txt and "JOURNAL_RC=0" in r.stderr and sorted(os.walk(home)) == before,
           f"args={a!r} out={r.stdout[:120]!r} err={r.stderr[:120]!r} txt={txt[:200]!r}")
        open(args, "w").close()

        # J2 — cut at the cap
        big = os.path.join(tmp, "big.j")
        with open(big, "wb") as fh:
            fh.write(b"\n".join(base64.b64encode(os.urandom(90)) for _ in range(3000)) + b"\n")
        env["FAKE_BOT"] = big
        cap0 = C.JOURNAL_MAX_GZ_BYTES
        C.JOURNAL_MAX_GZ_BYTES = 4096
        r2 = C.copy_journal_day([("TSLA", "10.0.0.2")], DAY, os.path.join(tmp, "j2"), inbox_dir=os.path.join(tmp, "noinbox"))
        C.JOURNAL_MAX_GZ_BYTES = cap0
        env["FAKE_BOT"] = bot
        gz2 = os.path.join(tmp, "j2", DAY, "TSLA.journal.gz")
        man2 = open(os.path.join(tmp, "j2", DAY, C.JOURNAL_MANIFEST)).read()
        ck("J2", r2 == {"TSLA": "truncated"} and os.path.getsize(gz2) == 4096 and "\ttruncated\t" in man2
           and f"timeout {C.JOURNAL_REMOTE_S} " in cmd and f"head -c {C.JOURNAL_MAX_GZ_BYTES}" in cmd
           and calls[-1][2] == C.JOURNAL_BOX_S and C.JOURNAL_MAX_GZ_BYTES <= 16 * 2**20
           and C.JOURNAL_BOX_S <= 300,
           f"status={r2} size={os.path.getsize(gz2) if os.path.exists(gz2) else None} man={man2!r}")

        # J3 — files and manifest
        root = os.path.join(tmp, "botlogs")
        dd = os.path.join(root, DAY)
        os.makedirs(dd)
        open(os.path.join(dd, "SPX.txt"), "w").write("# SPX extract\n")
        st3 = C.copy_journal_day([("SPX", "10.0.0.1"), ("DEAD", "10.0.0.9")], DAY, root,
                                 inbox_dir=os.path.join(tmp, "noinbox"))
        g3 = gzip.open(os.path.join(dd, "SPX.journal.gz")).read().decode() if os.path.exists(
            os.path.join(dd, "SPX.journal.gz")) else ""
        man = [ln.split("\t") for ln in open(os.path.join(dd, C.JOURNAL_MANIFEST)).read().splitlines()]
        rows = {f[0]: dict(zip(man[0], f)) for f in man[1:]}
        ck("J3", st3 == {"SPX": "ok", "DEAD": "NOT READ"} and "Service mode: PAPER" in g3 and g3.count("\n") == 4
           and rows["SPX"]["status"] == "ok" and rows["SPX"]["lines"] == "4" and len(rows["SPX"]["sha256"]) == 16
           and rows["DEAD"]["status"] == "NOT READ" and "ssh rc=255" in rows["DEAD"]["note"]
           and not os.path.exists(os.path.join(dd, "DEAD.journal.gz"))
           and sorted(f for f in os.listdir(dd) if f.endswith(".txt")) == ["SPX.txt"]
           and open(os.path.join(dd, "SPX.txt")).read() == "# SPX extract\n",
           f"status={st3} rows={rows} files={os.listdir(dd)}")

        # J4 — the feed windows
        inbox = os.path.join(tmp, "inbox")
        os.makedirs(inbox)
        with open(os.path.join(inbox, DAY + ".jsonl"), "w") as fh:
            for row in ({"box": "GOOGL", "kind": "event", "type": "BLIND", "ts": BLIND_TS, "text": "BOT IS BLIND"},
                        {"box": "GOOGL", "kind": "action", "action": "RESTART_FEED", "result": "done", "ts": RESTART_TS},
                        {"box": "GOOGL", "kind": "event", "type": "SIGHT", "ts": RESTART_TS + 9},
                        {"box": "AMZN", "kind": "event", "type": "BLIND", "ts": BLIND_TS + 3600}):
                fh.write(json.dumps(row) + "\n")
            fh.write("not json\n")
        open(args, "w").close()
        del calls[:]
        st4 = C.copy_journal_day([("GOOGL", "10.0.0.3"), ("QQQ", "10.0.0.4")], DAY, root, inbox_dir=inbox)
        a4 = open(args).read()
        fl = open(os.path.join(dd, "GOOGL.feed.log")).read() if os.path.exists(os.path.join(dd, "GOOGL.feed.log")) else ""
        man = [ln.split("\t") for ln in open(os.path.join(dd, C.JOURNAL_MANIFEST)).read().splitlines()]
        rows = {f[0]: dict(zip(man[0], f)) for f in man[1:]}
        w_lo, w_hi = int(BLIND_TS) - C.FEED_PAD_S, int(RESTART_TS) + C.FEED_PAD_S
        feeds = [c for c in calls if "candle-feed" in c[1]]
        ck("J4", st4 == {"GOOGL": "ok", "QQQ": "ok"} and C.FEED_PAD_S == 300
           and f"-u candle-feed --since @{w_lo} --until @{w_hi} " in a4 and a4.count("-u candle-feed") == 1
           and len(feeds) == 1 and feeds[0][0] == "GOOGL" and feeds[0][2] == C.FEED_BOX_S
           and "keepalive missed" in fl and "BLIND alert 09:34" in fl and "RESTART_FEED done 09:35" in fl
           and "BOT IS BLIND (journal) 09:34" in fl and "1 window(s)" in fl
           and not os.path.exists(os.path.join(dd, "QQQ.feed.log")) and rows["GOOGL"]["feed"] == "1 window(s)"
           and rows["QQQ"]["feed"] == "none" and rows["QQQ"]["lines"] == "5" and rows["SPX"]["status"] == "ok"
           and C.feed_windows([(100, "a"), (5000, "b")]) == [(-200, 400), (4700, 5300)],
           f"status={st4} args={a4!r} feed={fl[:300]!r} rows={rows}")

        # J5 — the backfill
        broot = os.path.join(tmp, "bf")
        os.makedirs(os.path.join(broot, "2026-11-25"))
        open(os.path.join(broot, "2026-11-25", "SPX.journal.gz"), "wb").write(gzip.compress(b""))
        bd = C.backfill_days(broot, "SPX", "2026-12-01")
        mx0, bk0 = C.JOURNAL_BACKFILL_MAX, C.JOURNAL_BACKFILL_DAYS
        C.JOURNAL_BACKFILL_DAYS, C.JOURNAL_BACKFILL_MAX = 8, 3
        bd8 = C.backfill_days(broot, "SPX", "2026-12-01")
        del calls[:]
        with redirect_stdout(io.StringIO()):
            got = C.copy_journals([("SPX", "10.0.0.1")], "2026-12-01", broot, inbox_dir=os.path.join(tmp, "noinbox"))
        C.JOURNAL_BACKFILL_DAYS, C.JOURNAL_BACKFILL_MAX = bk0, mx0
        order = [c[1].split("--since @", 1)[1].split()[0] for c in calls if "optionsbot" in c[1]]
        want_days = ["2026-12-01", "2026-11-23", "2026-11-24", "2026-11-27"]
        want = [str(int(C.ettime.et_bounds(d, d)[0])) for d in want_days]
        again = C.backfill_days(broot, "SPX", "2026-12-01")
        ck("J5", bd8 == ["2026-11-23", "2026-11-24", "2026-11-27"] and order == want
           and list(got) == want_days and len(bd) == C.JOURNAL_BACKFILL_MAX
           and "2026-11-27" not in again and "2026-11-25" not in again
           and not {"2026-11-26", "2026-11-28", "2026-11-29"} & set(bd + bd8 + again)
           and C.JOURNAL_BACKFILL_DAYS >= 14,
           f"backfill={bd} (8 days: {bd8}) asked={order} want={want} got={list(got)} again={again}")

        # J6 — the prune
        proot = os.path.join(tmp, "prune")
        for d, files in (("2026-08-31", ("SPX.journal.gz", "SPX.feed.log", "SPX.txt", C.JOURNAL_MANIFEST)),
                         ("2026-09-01", ("SPX.journal.gz", "SPX.feed.log", "SPX.txt"))):
            os.makedirs(os.path.join(proot, d))
            for f in files:
                open(os.path.join(proot, d, f), "w").write("x")
        gone = C.prune_journals(proot, "2026-11-30")
        left = {d: sorted(os.listdir(os.path.join(proot, d))) for d in sorted(os.listdir(proot))}
        ck("J6", C.JOURNAL_KEEP_DAYS >= 90 and sorted(os.path.basename(g) for g in gone) == ["SPX.feed.log",
                                                                                            "SPX.journal.gz"]
           and left == {"2026-08-31": sorted(["SPX.txt", C.JOURNAL_MANIFEST]),
                        "2026-09-01": ["SPX.feed.log", "SPX.journal.gz", "SPX.txt"]},
           f"gone={gone} left={left}")

        # J7 — a full disk
        real_du = C.shutil.disk_usage
        C.shutil.disk_usage = lambda p: real_du(p)._replace(free=C.JOURNAL_MIN_FREE_BYTES - 1)
        del calls[:]
        with redirect_stdout(io.StringIO()) as so:
            g7 = C.copy_journals([("SPX", "10.0.0.1")], DAY, os.path.join(tmp, "full"))
        C.shutil.disk_usage = real_du
        m7 = open(os.path.join(tmp, "full", DAY, C.JOURNAL_MANIFEST)).read()
        ck("J7", g7 == {DAY: {"SPX": "SKIPPED"}} and not calls and "SKIPPED" in m7 and "SKIPPED" in so.getvalue()
           and C.JOURNAL_MIN_FREE_BYTES >= 2**30,
           f"got={g7} calls={len(calls)} man={m7!r}")

        # J8 — retired boxes
        del calls[:]
        with redirect_stdout(io.StringIO()):
            C.copy_journals([(s, "10.0.0.%d" % i) for i, s in enumerate(("NVDA", "AMD", "META", "CRM", "AVGO"))],
                            DAY, os.path.join(tmp, "ret"))
            none_asked = not calls
            C.config.RETIRED_BOXES = {"UNH": "2026-12-01"}
            C.copy_journals([("UNH", "10.0.0.7"), ("CVX", "10.0.0.8")], DAY, os.path.join(tmp, "ret2"),
                            inbox_dir=os.path.join(tmp, "noinbox"))
            del C.config.RETIRED_BOXES
        asked = sorted({c[0] for c in calls})
        ck("J8", none_asked and asked == ["CVX"], f"retired asked: none={none_asked} then {asked}")

        # J9 — inside copy_botlogs, after the extract
        del calls[:]
        C.fleet.get_fleet = lambda syms: [(s, "10.0.0.%d" % i, "running") for i, s in enumerate(syms)]
        j9 = os.path.join(tmp, "j9", "botlogs", DAY)
        with redirect_stdout(io.StringIO()):
            h = C.copy_botlogs(["SOFI"], DAY, False, out_dir=j9)
            fin = C.finish_botlogs(h, wait_s=60)
            seq = ["extract" if "bot.log" in c[1] else "journal" if "optionsbot --since" in c[1] else "other"
                   for c in calls]
            del calls[:]
            h2 = C.copy_botlogs(["SOFI"], DAY, False, out_dir=os.path.join(tmp, "j9b", DAY), journals=False)
            C.finish_botlogs(h2, wait_s=60)
            seq2 = ["extract" if "bot.log" in c[1] else "journal" for c in calls]
            hd = C.copy_botlogs(["SOFI"], DAY, True, out_dir=os.path.join(tmp, "j9dry"))
        unit = open(os.path.join(ROOT, "alert_triage.py")).read()
        otv5 = os.path.expanduser(os.environ.get("DTP_CONTROL_REPO", "~/OTV5"))
        svc = os.path.join(otv5, "deploy", "candle-feed.service")
        ck("J9", fin and seq[:2] == ["extract", "journal"] and set(seq[2:]) <= {"journal"} and os.path.exists(os.path.join(j9, "SOFI.journal.gz"))
           and os.path.exists(os.path.join(j9, "SOFI.txt")) and seq2 == ["extract"] and hd is None
           and not os.path.exists(os.path.join(tmp, "j9dry")) and C.BOTLOG_JOIN_S <= 10
           and "systemctl restart %s" % C.FEED_UNIT in unit
           and (not os.path.exists(svc) or "SyslogIdentifier=%s" % C.FEED_UNIT in open(svc).read()),
           f"seq={seq} seq2={seq2} dry={hd} fin={fin}")

        # J10 — read only, no secret; the readers see the same boxes
        fc = C.feed_cmd([(w_lo, w_hi)])
        bad = [w for w in ("printenv", " env ", "env |", "/proc/", ".env", "systemctl show", "systemctl cat",
                           "/etc/systemd", "Environment", "sudo", " > ", ">>", "tee ") for c in (cmd, fc) if w in c]
        import daily_recap as DR
        import review_kit as RK
        r10 = os.path.join(tmp, "r10")
        os.makedirs(os.path.join(r10, DAY))
        open(os.path.join(r10, DAY, "QQQ.txt"), "w").write(
            "# QQQ extract\n2026-11-30 14:15:29 [INFO ] __main__: Service mode: LIVE | QQQ | risk\n")
        s_before, m_before = DR.botlog_summary(DAY, r10), RK.box_modes(DAY, r10)
        for f in ("QQQ.journal.gz", "GOOGL.journal.gz", "GOOGL.feed.log", C.JOURNAL_MANIFEST):
            open(os.path.join(r10, DAY, f), "w").write("Service mode: LIVE\n")
        s_after, m_after = DR.botlog_summary(DAY, r10), RK.box_modes(DAY, r10)
        ck("J10", not bad and "journalctl -u optionsbot" in cmd and "journalctl -u candle-feed" in fc
           and s_before == s_after and len(s_after) == 1 and dict(m_before) == dict(m_after) == {"QQQ": "LIVE"},
           f"bad={bad} summary {s_before} -> {s_after} modes {m_before} -> {m_after}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print()
    miss = [n for n in ALL if n not in RAN]
    if FAILS or miss:
        print("RED — %s%s" % (", ".join(FAILS), (" (not run: %s)" % miss) if miss else ""))
        return 1
    print("GREEN — %d checks" % len(RAN))
    return 0


if __name__ == "__main__":
    sys.exit(main())
