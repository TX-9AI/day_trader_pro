#!/usr/bin/env python3
"""
day_trader_pro/tests/check_forward_reads.py  v1.1
v1.1  2026-12-28  dtp r637 / SD.8 (study_dispatch v1.13). A count-only SHORT (WS.41, run sd20261227T0716: n 11 of 15,
      "sessions_scored": [], the counted days in "sessions_read_for_count") was refused "INVALID (sessions_scored is
      empty)" and would be re-dispatched every night on the same span. NEW FR10-FR12; FR1-FR9 unchanged.
v1.0  2026-12-27  dtp r631 / SD.7 (Saturday brief 2026-12-26 R4 (a) and (b)). study_dispatch v1.12: every due forward
      read can be seen and run (a worded sealed span is read from the item's own words; a design run's frozen folder
      takes its forward seal on proof the finalist was frozen blind; the frozen folder is the one whose seal spans the
      queue's span; what cannot be read is named OVERDUE), and the box runner resumes an agent that ended its turn
      before RESULT.json (no background jobs; WS.46 INVALID 12-23/24/25).
No box, no ssh, no S3, no Telegram, no claude: fixtures in a scratch folder; FR8 runs the REAL runner text through bash
with a fake claude, a fake python and every box path pointed into the scratch folder.
  FR1  legacy_forward_span: "Sealed: every PARK trade from 2026-11-30" -> 2026-11-30..b; "Sealed 12-04..12-18" (year-less)
       -> 2026-12-04; a range across the new year takes the year before b; the Status's "sessions from <date>" when the
       Days line has no Sealed clause; no words, or a start after b -> None; no "FORWARD to" -> None
  FR2  due_blind_items: a worded item past its date is due with blind.legacy; one not yet at its date is not; a
       control-only item and an unreadable one are OVERDUE (listed, not due); a canonical item is unchanged
  FR3  adopt_check: the design folder passes; SEAL.txt edited, FROZEN.json edited, the ack naming another sha, an ack
       after the span's first session opened ("not provably blind"), a seal later than the ack and a seal that is
       already a forward seal are each refused with their reason
  FR4  a run adopts a worded item (WS.41 shape): the queue gains ONE "- Sealed span: FORWARD 2026-11-30..2026-12-18" line
       and a Note, the old seal pair is kept as *.superseded_<day>, the new pair is read-only and pins FROZEN_SHA256
       and the SPAN, blind_precheck passes, the item is QUEUED at tier -1, no alert; a canonical item (WS.59 shape) is
       adopted with its queue text byte-identical
  FR5  a tampered folder -> REFUSED with ONE critical "CANNOT BE PROVEN BLIND" push, queue and folder untouched; a late
       ack -> OVERDUE in NOT MEASURED, no push, untouched; a worded item with no folder -> OVERDUE, no push;
       --no-update-queue -> NOT RUN, untouched
  FR6  frozen_folder: the earliest named folder whose seal spans the queue's span wins over a later blind-read copy
       holding the old span (WS.44 shape); with no span match, the latest as before
  FR7  `plan` is read-only: it names "would re-seal", "ready", "REFUSED" and "OVERDUE <id>" and changes no byte or
       mtime in the queue or the studies folder
  FR8  the runner: claude starts with CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1 and --session-id S; an exit 0 with no
       RESULT.json stops the agent's leftover job and resumes S (--resume S, the same env), "RESUME 1" in status.txt,
       then RESULT.json; a claude that never writes is resumed exactly RUNNER_RESUMES times; a failed exit or a
       RESULT.json on the first turn is never resumed; status.txt still ends with one exit= line
  FR9  both briefs carry the foreground rule; RESUME_PROMPT holds no double quote or dollar sign; RUNNER_RESUMES is a
       constant (2), never read from the environment
  FR10 validate_blind: the WS.41 RESULT.json (SHORT, n 11, "sessions_scored": [], ev null, ci [null, null], fifteen
       days in "sessions_read_for_count", "short_of") is accepted, and so is ci null; an empty "sessions_scored" is
       still INVALID for a PASS, a FAIL, a SHORT with no or an empty "sessions_read_for_count", a read day outside
       the sealed span, an EV given, a CI given and a SHORT with no "short_of"
  FR11 the real finish path (no box: ssh fails, the result already in the read's folder): the WS.41 count-only SHORT
       on 2026-11-30..2026-12-18 goes blind_close -> reseal_forward: the queue's ONE "- Sealed span:" line and Status
       move to the sealed span + BLIND_EXTEND (10) sessions, the frozen folder's SEAL pair pins the new span and the
       same FROZEN_SHA256, the old pair is kept, state FORWARD, nothing in NOT MEASURED, the next night's precheck
       passes on the new span and the item is no longer due on the old one; a read day outside the span -> INVALID,
       queue and folder untouched
  FR12 the blind brief tells a count-only SHORT to list its read days in "sessions_read_for_count" (inside the span)
       with ev and ci null, and its RESULT.json template carries the key; BLIND_EXTEND is the constant 10, never read from the environment
"""
import hashlib
import io
import re
import contextlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)
import study_dispatch as sd  # noqa: E402

FAILS, RAN = [], []
SB = tempfile.mkdtemp(prefix="check_forward_reads_")
ET = sd.ET


def ck(n, ok, msg=""):
    RAN.append(n)
    print(f"  {n:<4} {'PASS' if ok else 'FAIL'}  {msg}")
    if not ok:
        FAILS.append(n)


def w(p, s, mode=None):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as fh:
        fh.write(s)
    if mode is not None:
        os.chmod(p, mode)


def studies_dir():
    """a scratch .../studies folder (the dispatcher finds a folder by the "/studies/<ID>_<date>" its item names)"""
    d = os.path.join(tempfile.mkdtemp(dir=SB), "studies")
    os.makedirs(d)
    return d


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def item_block(iid, status, days, folder=None, extra=""):
    fo = f" ({folder})" if folder else ""
    return (f"### {iid} — a study\n- Status: {status}{fo}\n- Setup: PARK\n- Days: {days}\n{extra}"
            f"- Pass bar (written now): EV above 0.\n- Run budget: up to 3 hours\n\n---\n")


def queue(*blocks):
    return "# queue\n\n## HOW AN ITEM IS RUN\nrules\n\n## QUEUE\n\n" + "".join(blocks) + "\n## DONE\n"


def design_folder(studies, name, sealed_at="2026-11-24T22:15:31Z", acked="2026-11-24T17:22:50.445658-05:00",
                  frozen='{"finalist": "C"}\n', forward_span=None):
    d = os.path.join(studies, name)
    os.makedirs(d, exist_ok=True)
    seal = f"SEALED_AT {sealed_at}\nSEALED_BY study_dispatch run sd1, on control, before the agent started\nITEM X\n"
    if forward_span:
        seal += f"FROZEN_SHA256 {sha(frozen)} (FROZEN.control.json, acked {acked})\nSPAN FORWARD {forward_span}\n"
    seal += "--- the item as sealed ---\nbody\n"
    for f, t in (("SEAL.txt", seal), ("SEAL.control.txt", seal), ("FROZEN.json", frozen),
                 ("FROZEN.control.json", frozen), ("FROZEN.ack", f"FROZEN_RECEIVED {acked} {sha(frozen)}\n"),
                 ("RESULT.json", json.dumps({"window_ev": 1.0, "window_ci": [0, 2]})), ("status.txt", "x\n")):
        w(os.path.join(d, f), t)
    return d


class Ops:
    def __init__(self, t):
        self.t, self.alerts, self.bucket = t, [], ""

    def now(self):
        return self.t

    def in_warehouse(self, b):
        return True

    def alert(self, kind, text):
        self.alerts.append((kind, text))
        return True


def snap(*roots):
    out = {}
    for r in roots:
        for dp, _dn, fn in os.walk(r):
            for f in fn:
                p = os.path.join(dp, f)
                out[p] = (open(p, "rb").read(), os.stat(p).st_mtime_ns)
    return out


def dispatcher(q, studies, t, update_queue=True):
    out = tempfile.mkdtemp(dir=SB)
    ops = Ops(t)
    d = sd.Dispatcher(ops, t.replace(hour=23), out, queue_path=q, claims_dir=tempfile.mkdtemp(dir=SB),
                      studies=studies, update_queue=update_queue, run_id="sdtest")
    return d, ops


WS41_DAYS = ("Design: every PARK trade 10-26..11-24 (n=64), tuned on. Sealed: every PARK trade from 2026-11-30 (after "
             "WS.6's 11-27 forward date; the 11-27 half day opens nothing), scored once at the first close at or after "
             "12-18 when the sealed set holds at least 15 PARK trades; WS.39's 12-04..12-18 index days were never read.")


WS41_READ = ["2026-11-30", "2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-07", "2026-12-08",
             "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17",
             "2026-12-18"]
# the WS.41 RESULT.json of run sd20261227T0716 (studies/WS.41_20261227), as the box wrote it, abridged texts
WS41_RESULT = {"id": "WS.41", "n": 11, "ev": None, "ci": [None, None], "sessions_scored": [],
               "sessions_read_for_count": WS41_READ, "fees_per_trade": 4.88, "verdict": "SHORT", "outcome": "NONE",
               "short_of": "the item needs at least 15 sealed PARK trades (Days: Sealed); 2026-11-30..2026-12-18 "
                           "holds 11 (index 7, equity 4)",
               "positive_control": "PASS, reproduced exactly on design days 10-26..11-24",
               "one_line": "Only 11 PARK trades closed in the sealed span against the 15 the item requires.",
               "recommendation": "No change for now.", "data_gaps": []}


def blind_dest(folder, res, dest=None):
    """a blind read's folder as finish() leaves it: the shipped SEAL / FROZEN / ack back unchanged, and RESULT.json"""
    dest = dest or tempfile.mkdtemp(dir=SB)
    os.makedirs(dest, exist_ok=True)
    for src, dst in (("SEAL.control.txt", "SEAL.txt"), ("SEAL.control.txt", "SEAL.control.txt"),
                     ("FROZEN.control.json", "FROZEN.json"), ("FROZEN.ack", "FROZEN.ack")):
        shutil.copyfile(os.path.join(folder, src), os.path.join(dest, dst))
    w(os.path.join(dest, "RESULT.json"), json.dumps(res))
    return dest


def main():
    T0 = datetime(2026, 12, 28, 17, 20, tzinfo=ET)
    # FR1
    L = sd.legacy_forward_span
    got1 = {
        "from": L("- Days: " + WS41_DAYS, "FORWARD to 2026-12-18 — x"),
        "range": L("- Days: Design 10-26..11-23. Sealed 12-04..12-18 (11 sessions).", "FORWARD to 2026-12-18 — x"),
        "newyear": L("- Days: Sealed 12-28..01-08, scored once.", "FORWARD to 2027-01-08"),
        "status": L("- Days: Design: every session outside the sealed span.",
                    "FORWARD to 2026-12-28 — the anchor ... frozen and forwarded to the sessions from 2026-12-11."),
        "none": L("- Days: FORWARD to 2026-12-03 (new trades from 11-23 only).", "FORWARD to 2026-12-03 (added)"),
        "after": L("- Days: Sealed: sessions from 2026-12-21 on.", "FORWARD to 2026-12-18"),
        "nofwd": L("- Days: " + WS41_DAYS, "OPEN (added)"),
    }
    ok1 = (got1["from"] and got1["from"][:2] == ("2026-11-30", "2026-12-18")
           and got1["range"] and got1["range"][:2] == ("2026-12-04", "2026-12-18")
           and got1["newyear"] and got1["newyear"][:2] == ("2026-12-28", "2027-01-08")
           and got1["status"] and got1["status"][:2] == ("2026-12-11", "2026-12-28")
           and got1["none"] is None and got1["after"] is None and got1["nofwd"] is None)
    ck("FR1", ok1, "%r" % got1)

    # FR2
    st2 = studies_dir()
    q2 = queue(item_block("WS.41", "FORWARD to 2026-12-18 — x", WS41_DAYS, f"/home/x/reviews/studies/WS.41_20261124"),
               item_block("WS.45", "FORWARD to 2027-01-08 — x", "Sealed: index PARK sessions from 2026-12-21."),
               item_block("WS.43", "FORWARD to 2026-12-24 — x", "Sealed: forward from 2026-11-25.",
                          extra="- Run (control only, never dispatched to a box): run_study.py sealed\n"),
               item_block("WS.31", "FORWARD to 2026-12-03 (added)", "FORWARD to 2026-12-03 (new trades from 11-23 only)."),
               item_block("WS.59", "FORWARD to 2026-12-29 — x", "Design: outside the sealed span.",
                          extra="- Sealed span: FORWARD 2026-12-14..2026-12-24 (next 10 sessions)\n"))
    items = sd.parse_queue(q2)
    od = []
    due, wait = sd.due_blind_items(items, "2026-12-28", None, overdue=od)
    dd = {x["id"]: x["blind"] for x in due}
    odd = dict(od)
    ok2 = (set(dd) == {"WS.41", "WS.59"} and dd["WS.41"].get("legacy") and dd["WS.41"]["start"] == "2026-11-30"
           and "legacy" not in dd["WS.59"] and dd["WS.59"] == {"start": "2026-12-14", "end": "2026-12-24"}
           and set(odd) == {"WS.43", "WS.31"} and "control-only" in odd["WS.43"] and "no sealed start" in odd["WS.31"])
    ck("FR2", ok2, "due %r overdue %r" % (dd, od))

    # FR3
    st3 = studies_dir()
    span = {"start": "2026-11-30", "end": "2026-12-18"}
    good = design_folder(st3, "WS.41_20261124")
    r_ok = sd.adopt_check(good, span)
    cases = {}
    for name, mut in (("seal", lambda d: w(os.path.join(d, "SEAL.txt"), "edited\n")),
                      ("frozen", lambda d: w(os.path.join(d, "FROZEN.json"), "{}\n")),
                      ("acksha", lambda d: w(os.path.join(d, "FROZEN.ack"), "FROZEN_RECEIVED 2026-11-24T17:22:50-05:00 "
                                             + "0" * 64 + "\n"))):
        d = design_folder(st3, f"WS.41_x{name}")
        mut(d)
        cases[name] = sd.adopt_check(d, span)[1]
    cases["late"] = sd.adopt_check(design_folder(st3, "WS.41_late", acked="2026-11-30T09:31:00-05:00"), span)[1]
    cases["sealafter"] = sd.adopt_check(design_folder(st3, "WS.41_sa", sealed_at="2026-11-25T01:00:00Z"), span)[1]
    cases["forward"] = sd.adopt_check(design_folder(st3, "WS.41_fw", forward_span="2026-11-30..2026-12-18"), span)[1]
    ok3 = (r_ok[0] and r_ok[2]["frozen_sha"] == sha('{"finalist": "C"}\n')
           and "SEAL.txt differs" in cases["seal"] and "FROZEN.json differs" in cases["frozen"]
           and "FROZEN.ack names" in cases["acksha"] and cases["late"].startswith(sd.ACK_LATE)
           and "later than the ack" in cases["sealafter"] and "already carries FROZEN_SHA256" in cases["forward"])
    ck("FR3", ok3, "ok %r cases %r" % (r_ok[:2], cases))

    # FR4
    st4 = studies_dir()
    f41 = design_folder(st4, "WS.41_20261124")
    f59 = design_folder(st4, "WS.59_20261211", sealed_at="2026-12-11T22:15:00Z",
                        acked="2026-12-11T17:31:51.075962-05:00")
    q4 = os.path.join(SB, "q4.md")
    b59 = item_block("WS.59", "FORWARD to 2026-12-24 — x", "Design: outside the sealed span.",
                     f"{st4}/WS.59_20261211", extra="- Sealed span: FORWARD 2026-12-14..2026-12-24 (10 sessions)\n")
    w(q4, queue(item_block("WS.41", "FORWARD to 2026-12-18 — x", WS41_DAYS, f"{st4}/WS.41_20261124"), b59))
    d4, ops4 = dispatcher(q4, st4, T0)
    got4 = d4.blind_items(sd.parse_queue(open(q4).read()))
    qt = open(q4).read()
    seal41 = open(os.path.join(f41, "SEAL.txt")).read()
    sf = sd.seal_fields(seal41)
    ok4 = (sorted(x["id"] for x in got4) == ["WS.41", "WS.59"]
           and qt.count("- Sealed span: FORWARD 2026-11-30..2026-12-18") == 1 and "- Note 2026-12-28: adopted" in qt
           and b59 in qt
           and os.path.exists(os.path.join(f41, "SEAL.txt.superseded_20261228"))
           and os.path.exists(os.path.join(f41, "SEAL.control.txt.superseded_20261228"))
           and not (os.stat(os.path.join(f41, "SEAL.txt")).st_mode & stat.S_IWUSR)
           and sf == {"frozen_sha": sha('{"finalist": "C"}\n'), "span": ("2026-11-30", "2026-12-18")}
           and sd.blind_precheck(f41, {"start": "2026-11-30", "end": "2026-12-18"})[0]
           and sd.seal_fields(open(os.path.join(f59, "SEAL.control.txt")).read())["span"] == ("2026-12-14", "2026-12-24")
           and all(d4.state["items"][i]["status"] == "QUEUED" and d4.state["items"][i]["tier"] == -1
                   for i in ("WS.41", "WS.59"))
           and not ops4.alerts)
    ck("FR4", ok4, "got %r alerts %r status %r" % ([x["id"] for x in got4], ops4.alerts,
                                                   {k: v.get("status") for k, v in d4.state["items"].items()}))

    # FR5
    st5 = studies_dir()
    ft = design_folder(st5, "WS.41_20261124")
    w(os.path.join(ft, "FROZEN.json"), '{"finalist": "B"}\n')
    design_folder(st5, "WS.42_20261124", acked="2026-12-21T10:00:00-05:00")
    q5 = os.path.join(SB, "q5.md")
    w(q5, queue(item_block("WS.41", "FORWARD to 2026-12-18 — x", WS41_DAYS, f"{st5}/WS.41_20261124"),
                item_block("WS.42", "FORWARD to 2026-12-21 — x", "Sealed: Runaway sessions from 2026-12-21 on.",
                           f"{st5}/WS.42_20261124"),
                item_block("WS.40", "FORWARD to 2026-12-18 — x", "Sealed = every QQQ fire from 2026-11-24 on.")))
    before = snap(st5, q5)
    d5, ops5 = dispatcher(q5, st5, T0)
    got5 = d5.blind_items(sd.parse_queue(open(q5).read()))
    nm = " | ".join(d5.state["not_measured"])
    s5 = {k: v.get("status", "") for k, v in d5.state["items"].items()}
    st5b = studies_dir()
    design_folder(st5b, "WS.41_20261124")
    q5b = os.path.join(SB, "q5b.md")
    w(q5b, queue(item_block("WS.41", "FORWARD to 2026-12-18 — x", WS41_DAYS, f"{st5b}/WS.41_20261124")))
    before_b = snap(st5b, q5b)
    d5b, ops5b = dispatcher(q5b, st5b, T0, update_queue=False)
    got5b = d5b.blind_items(sd.parse_queue(open(q5b).read()))
    ok5 = (got5 == [] and before == snap(st5, q5) and len(ops5.alerts) == 1 and ops5.alerts[0][0] == "critical"
           and "CANNOT BE PROVEN BLIND" in ops5.alerts[0][1] and "WS.41" in ops5.alerts[0][1]
           and s5["WS.41"].startswith("REFUSED") and s5["WS.42"].startswith("OVERDUE (not provably blind")
           and s5["WS.40"].startswith("OVERDUE (past its date, but no study folder")
           and "WS.42: OVERDUE" in nm and "WS.40: OVERDUE" in nm
           and got5b == [] and before_b == snap(st5b, q5b) and not ops5b.alerts
           and d5b.state["items"]["WS.41"]["status"].startswith("NOT RUN"))
    ck("FR5", ok5, "alerts %r status %r nm %r; no-update %r" % (ops5.alerts, s5, nm[:300],
                                                               d5b.state["items"].get("WS.41")))

    # FR6
    st6 = studies_dir()
    design_folder(st6, "WS.44_20261125", acked="2026-11-25T17:00:00-05:00", forward_span="2026-12-10..2027-01-11")
    design_folder(st6, "WS.44_20261224", acked="2026-11-25T17:00:00-05:00", forward_span="2026-12-10..2026-12-23")
    txt = f"x ({st6}/WS.44_20261125) y ({st6}/WS.44_20261224)"
    a6 = sd.frozen_folder({"id": "WS.44", "text": txt, "blind": {"start": "2026-12-10", "end": "2027-01-11"}}, st6)
    b6 = sd.frozen_folder({"id": "WS.44", "text": txt, "blind": {"start": "2026-12-10", "end": "2027-02-01"}}, st6)
    c6 = sd.frozen_folder({"id": "WS.44", "text": txt}, st6)
    ok6 = (a6 == os.path.join(st6, "WS.44_20261125") and b6 == os.path.join(st6, "WS.44_20261224")
           and c6 == os.path.join(st6, "WS.44_20261224"))
    ck("FR6", ok6, "match %s nomatch %s nospan %s" % (a6, b6, c6))

    # FR7
    st7 = studies_dir()
    design_folder(st7, "WS.41_20261124")
    design_folder(st7, "WS.59_20261211", sealed_at="2026-12-11T22:15:00Z", acked="2026-12-11T17:31:51-05:00",
                  forward_span="2026-12-14..2026-12-24")
    ft7 = design_folder(st7, "WS.42_20261124")
    w(os.path.join(ft7, "SEAL.txt"), "edited\n")
    q7 = os.path.join(SB, "q7.md")
    w(q7, queue(item_block("WS.41", "FORWARD to 2026-12-18 — x", WS41_DAYS, f"{st7}/WS.41_20261124"),
                item_block("WS.42", "FORWARD to 2026-12-21 — x", "Sealed: Runaway sessions from 2026-12-21 on.",
                           f"{st7}/WS.42_20261124"),
                item_block("WS.59", "FORWARD to 2026-12-24 — x", "Design: outside.", f"{st7}/WS.59_20261211",
                           extra="- Sealed span: FORWARD 2026-12-14..2026-12-24 (10 sessions)\n"),
                item_block("WS.31", "FORWARD to 2026-12-03 (added)", "FORWARD to 2026-12-03.")))
    b7 = snap(st7, q7)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc7 = sd.main(["plan", "--queue", q7, "--today", "2026-12-28", "--studies", st7,
                       "--out", os.path.join(SB, "out7")])
    o7 = out.getvalue()
    ok7 = (rc7 == 0 and b7 == snap(st7, q7) and "WS.41: forward blind read of 2026-11-30..2026-12-18 - would re-seal" in o7
           and "WS.59: forward blind read of 2026-12-14..2026-12-24 - ready" in o7
           and "WS.42: forward blind read of 2026-12-21..2026-12-21 - REFUSED (cannot adopt: SEAL.txt differs" in o7
           and "OVERDUE WS.31 - " in o7 and "3 forward blind read(s) due" in o7)
    ck("FR7", ok7, "rc %s unchanged %s out %r" % (rc7, b7 == snap(st7, q7), o7[-900:]))

    # FR8
    res8 = {}
    for case in ("resume", "never", "fail", "first"):
        res8[case] = run_runner(case)
    r, n, f, fi = res8["resume"], res8["never"], res8["fail"], res8["first"]
    ok8 = (r["calls"] and len(r["calls"]) == 2 and r["calls"][0]["sid"] and r["calls"][1]["resume"] == r["calls"][0]["sid"]
           and all(c["bg"] == "1" for c in r["calls"]) and r["result"] and "RESUME 1 " in r["status"]
           and "1 leftover job(s) stopped" in r["status"] and not r["leftover_alive"]
           and r["status"].strip().splitlines()[-1].startswith("exit=0")
           and len(n["calls"]) == 1 + sd.RUNNER_RESUMES and n["status"].count("RESUME ") == sd.RUNNER_RESUMES
           and n["status"].strip().splitlines()[-1].startswith("exit=0")
           and len(f["calls"]) == 1 and "RESUME" not in f["status"] and f["status"].strip().splitlines()[-1].startswith("exit=3")
           and len(fi["calls"]) == 1 and "RESUME" not in fi["status"])
    ck("FR8", ok8, "%r" % {k: (len(v["calls"]), v["status"][-160:], v.get("leftover_alive")) for k, v in res8.items()})

    # FR9
    bh = sd.build_brief({"id": "WS.1", "text": "x"}, "how", "r", "b", 10, "/w")
    rule = "Never start a background job and never end your"
    blind_ok = rule in sd.BLIND_BRIEF.replace("{foreground}", sd.FOREGROUND_RULE) and "{foreground}" in sd.BLIND_BRIEF
    src = open(sd.__file__).read()
    ok9 = (rule in bh and blind_ok and '"' not in sd.RESUME_PROMPT and "$" not in sd.RESUME_PROMPT
           and sd.RUNNER_RESUMES == 2 and re.search(r"^RUNNER_RESUMES = 2 +#[^\n]*$", src, re.M) is not None)
    ck("FR9", ok9, "brief rule %s blind %s" % (rule in bh, blind_ok))

    # FR10
    st10 = studies_dir()
    f10 = design_folder(st10, "WS.41_20261124", forward_span="2026-11-30..2026-12-18")
    sp10 = {"start": "2026-11-30", "end": "2026-12-18"}
    S10 = sd.file_sha(os.path.join(f10, "SEAL.control.txt"))
    F10 = sd.file_sha(os.path.join(f10, "FROZEN.control.json"))
    pr10 = {"result_at": "2026-12-27T07:23:25-05:00", "launched_at": "2026-12-27T07:16:37-05:00"}
    got10 = {}
    for name, edit in (("ws41", {}), ("ci_null", {"ci": None}),
                       ("pass", {"verdict": "PASS"}), ("fail", {"verdict": "FAIL"}),
                       ("no_read", "drop:sessions_read_for_count"), ("empty_read", {"sessions_read_for_count": []}),
                       ("outside", {"sessions_read_for_count": WS41_READ + ["2026-12-21"]}),
                       ("ev", {"ev": 3.5}), ("ci", {"ci": [-1.0, 2.0]}), ("no_short_of", {"short_of": ""})):
        r = dict(WS41_RESULT)
        if isinstance(edit, str):
            r.pop(edit.split(":", 1)[1])
        else:
            r.update(edit)
        got10[name] = sd.validate_blind(blind_dest(f10, r), S10, F10, sp10, pr10)[:2]
    bad = [k for k in got10 if k not in ("ws41", "ci_null")]
    ok10 = (got10["ws41"] == (True, "ok") and got10["ci_null"] == (True, "ok")
            and all(got10[k][0] is False for k in bad)
            and "outside the sealed span" in got10["outside"][1] and "short_of" in got10["no_short_of"][1]
            and all("sessions_scored is empty" in got10[k][1] for k in ("pass", "fail", "no_read", "empty_read")))
    ck("FR10", ok10, "%r" % got10)

    # FR11
    T11 = datetime(2026, 12, 27, 7, 23, 30, tzinfo=ET)
    ext = sd._seal_span_mod().extend_forward("2026-11-30", "2026-12-18", 10, sd._seal_span_mod().MAX_SESSIONS)
    r11 = {}
    for case, res in (("short", dict(WS41_RESULT)),
                      ("outside", dict(WS41_RESULT, sessions_read_for_count=WS41_READ + ["2026-12-21"]))):
        st11 = studies_dir()
        f11 = design_folder(st11, "WS.41_20261124", forward_span="2026-11-30..2026-12-18")
        q11 = os.path.join(SB, f"q11_{case}.md")
        w(q11, queue(item_block("WS.41", "FORWARD to 2026-12-18 — x", WS41_DAYS, f"{st11}/WS.41_20261124",
                                extra="- Sealed span: FORWARD 2026-11-30..2026-12-18 (adopted)\n")))
        d11, ops11 = dispatcher(q11, st11, T11)
        ops11.ssh = lambda ip, cmd, timeout=120: ((1, "", "no box in the gate") if "tar czf" in cmd
                                                  else (0, "CLEAN_DONE\n", ""))
        due11 = d11.blind_items(sd.parse_queue(open(q11).read()))
        if len(due11) != 1:
            r11[case] = {"due": [x["id"] for x in due11], "status": d11.state["items"]}
            continue
        it11 = due11[0]
        dest = d11.dest("WS.41")
        blind_dest(f11, res, dest)
        before = {k: v for k, v in snap(st11, q11).items() if not k.startswith(dest)}
        a11 = {"item": it11, "ip": "10.0.0.1", "seal_sha": sd.file_sha(os.path.join(f11, "SEAL.control.txt")),
               "proof": {"result_at": "2026-12-27T07:23:25-05:00", "launched_at": "2026-12-27T07:16:37-05:00"}}
        with contextlib.redirect_stdout(io.StringIO()):
            d11.finish("CVX", a11, False)
        qt11 = open(q11).read()
        it_after = next(x for x in sd.parse_queue(qt11) if x["id"] == "WS.41")
        od11 = []
        due_old, _wt = sd.due_blind_items(sd.parse_queue(qt11), "2026-12-28", None, overdue=od11)
        r11[case] = {"status": d11.state["items"]["WS.41"].get("status", ""), "nm": list(d11.state["not_measured"]),
                     "span": sd.forward_span(it_after["text"]), "nspan": qt11.count("- Sealed span:"),
                     "st": it_after["status"], "seal": sd.seal_fields(open(os.path.join(f11, "SEAL.control.txt")).read()),
                     "kept": os.path.exists(os.path.join(f11, "SEAL.control.txt.superseded_20261227")),
                     "pre": sd.blind_precheck(f11, {"start": ext["start"], "end": ext["end"]})[0] if ext else False,
                     "due_old": [x["id"] for x in due_old],
                     "untouched": before == {k: v for k, v in snap(st11, q11).items() if not k.startswith(dest)},
                     "fsha": sd.file_sha(os.path.join(f11, "FROZEN.control.json"))}
    s11, o11 = r11.get("short", {}), r11.get("outside", {})
    ok11 = (ext is not None and len(ext["added"]) == sd.BLIND_EXTEND == 10 and ext["start"] == "2026-11-30"
            and s11.get("status") == "FORWARD" and not s11.get("nm")
            and s11.get("span") == (ext["start"], ext["end"]) and s11.get("nspan") == 1
            and str(s11.get("st", "")).startswith(f"FORWARD to {ext['end']}")
            and s11.get("seal") == {"frozen_sha": s11.get("fsha"), "span": (ext["start"], ext["end"])}
            and s11.get("kept") and s11.get("pre") and s11.get("due_old") == []
            and str(o11.get("status", "")).startswith("INVALID") and "outside the sealed span" in o11.get("status", "")
            and o11.get("untouched") and o11.get("span") == ("2026-11-30", "2026-12-18"))
    ck("FR11", ok11, "ext %s; %r" % (ext and f"{ext['start']}..{ext['end']} +{len(ext['added'])}", r11))

    # FR12
    bb = sd.BLIND_BRIEF
    src12 = open(sd.__file__).read()
    ok12 = (re.search(r'^ +"sessions_read_for_count": \["YYYY-MM-DD", \.\.\.\] \(a count-only SHORT only: the days '
                      r'counted, inside the span\),$', bb, re.M) is not None
            and re.search(r'the count alone scores nothing:\s+"sessions_scored": \[\], "ev": null, "ci": null, and the '
                          r'sessions you read to count\s+listed in "sessions_read_for_count"', bb) is not None
            and re.search(r'"sessions_read_for_count" \(only days inside \{start\}\.\.\{end\}\)', bb) is not None
            and re.search(r"^BLIND_EXTEND = 10 +#[^\n]*$", src12, re.M) is not None
            and not re.search(r"environ[^\n]*BLIND_EXTEND|BLIND_EXTEND[^\n]*environ", src12))
    ck("FR12", ok12, "brief names sessions_read_for_count %s; ev/ci null %s" % (
        '"sessions_read_for_count"' in bb, '"ev": null' in bb and '"ci": null' in bb))

    shutil.rmtree(SB, ignore_errors=True)
    print()
    if FAILS:
        print("RED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
        return 1
    print("GREEN — every due forward read is seen and run or named (worded spans read, design seals adopted only on "
          "proof, the span-matching frozen folder), the runner resumes an agent that ends early, and a count-only "
          "SHORT is extended by 10 sessions instead of re-run every night (FR1-FR12)")
    return 0


def run_runner(case):
    d = tempfile.mkdtemp(dir=SB)
    item = os.path.join(d, "item")
    os.makedirs(os.path.join(item, "work"))
    w(os.path.join(item, "brief.txt"), "the brief\n")
    bindir = os.path.join(d, "bin")
    log = os.path.join(d, "calls.jsonl")
    fakepy = os.path.join(bindir, "fakepy")
    w(fakepy, "#!/bin/bash\necho faketoken\n", 0o755)
    # the fake claude: records its args and env; behaviour per case and call number
    w(os.path.join(bindir, "claude"), r'''#!/bin/bash
sid=""; res=""; prev=""
for a in "$@"; do
  [ "$prev" = "--session-id" ] && sid="$a"; [ "$prev" = "--resume" ] && res="$a"; prev="$a"
done
n=$(( $(wc -l < "%(log)s" 2>/dev/null || echo 0) + 1 ))
printf '{"sid": "%%s", "resume": "%%s", "bg": "%%s"}\n' "$sid" "$res" "${CLAUDE_CODE_DISABLE_BACKGROUND_TASKS:-}" >> "%(log)s"
case "%(case)s" in
  resume) if [ "$n" = 1 ]; then (setsid sleep 300 > /dev/null 2>&1 & echo $! > "%(d)s/leftover.pid"); exit 0
          else echo '{"verdict": "FAIL"}' > RESULT.json; exit 0; fi ;;
  never) exit 0 ;;
  fail) exit 3 ;;
  first) echo '{"verdict": "PASS"}' > RESULT.json; exit 0 ;;
esac
''' % {"log": log, "case": case, "d": d}, 0o755)
    runner = sd.RUNNER
    for a, b in (("sudo -n systemctl stop optionsbot candle-feed", "true"),
                 (sd.BOX_HOLD_FLAG, os.path.join(d, "data", "NO_MIDNIGHT_HALT"))):
        assert runner.count(a) >= 1, a
        runner = runner.replace(a, b)
    py_line = [ln for ln in runner.splitlines() if ln.startswith("PY=$(ls ")]
    assert len(py_line) == 1
    runner = runner.replace(py_line[0], f"PY={fakepy}")
    w(os.path.join(item, "runner.sh"), runner)
    env = dict(os.environ, PATH=bindir + ":" + os.environ.get("PATH", "/usr/bin:/bin"), HOME=d)
    env.pop("CLAUDE_CODE_DISABLE_BACKGROUND_TASKS", None)
    subprocess.run(["bash", os.path.join(item, "runner.sh"), "900"], cwd=item, env=env, capture_output=True,
                   text=True, timeout=120)
    calls = [json.loads(x) for x in open(log)] if os.path.exists(log) else []
    alive = None
    pf = os.path.join(d, "leftover.pid")
    if os.path.exists(pf):
        pid = int(open(pf).read().strip())
        time.sleep(0.3)
        try:
            with open(f"/proc/{pid}/stat") as fh:
                alive = fh.read().split()[2] != "Z"
        except OSError:
            alive = False
        if alive:
            try:
                os.kill(pid, 9)
            except OSError:
                pass
    return {"calls": calls, "status": open(os.path.join(item, "status.txt")).read(),
            "result": os.path.exists(os.path.join(item, "work", "RESULT.json")), "leftover_alive": alive}


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:                                   # noqa: BLE001
        print(f"\nRED — the gate could not run: {type(exc).__name__}: {exc}")
        sys.exit(1)
