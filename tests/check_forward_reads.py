#!/usr/bin/env python3
"""
day_trader_pro/tests/check_forward_reads.py  v1.0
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

    shutil.rmtree(SB, ignore_errors=True)
    print()
    if FAILS:
        print("RED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
        return 1
    print("GREEN — every due forward read is seen and run or named (worded spans read, design seals adopted only on "
          "proof, the span-matching frozen folder), and the runner resumes an agent that ends early (FR1-FR9)")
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
