#!/usr/bin/env python3
"""
day_trader_pro/tests/check_amendments.py  v1.0
v1.0  2026-12-29  dtp r639 / SD.9 (REC-20261228-8, study_dispatch v1.14) — a pre-registered amendment frozen beside a
      sealed study (WS.38's AMENDMENT_A1.md + AMENDMENT_A1.sha256 + design_a1.py, frozen 2026-12-28 23:02 UTC before
      the read due at the 2027-01-06 close) ships with the forward blind read, verified on control; the brief says it
      takes precedence over SEAL.txt where it says so and that the code it names is run only after its sha256 is
      checked; the accepted RESULT records which amendment(s) were applied.
No box, no ssh, no S3, no Telegram, no claude: fixtures in a scratch folder. AM9 reads the real WS.38 folder read-only
when it exists (it is never written) and proves no byte or mtime in it changed.
  AM1  blind_amendments on a WS.38-shaped folder: ok, one amendment with its sha, its .sha256 file and the named code
       (file, sha); a folder with no amendment -> ok, []; AMENDMENTS.txt (the crash-fix log) is not an amendment
  AM2  refusals, each with its reason: the .md edited after its .sha256, no .sha256, an orphan .sha256, a .sha256
       naming another file, a .sha256 with no sha, the named code missing, the named code edited
  AM3  build_blind_kit ships the amendment, its .sha256 and its named code into ctx/studies/FOLDER/ read-only, byte
       for byte, even with the ctx size caps at zero; work/ is still SEAL.txt FROZEN.json FROZEN.ack only; the item's
       blind record names the shipped amendment
  AM4  build_blind_kit on a folder whose amendment does not match its .sha256 raises "AMENDMENT REFUSED" and writes
       no tar
  AM5  the brief: amendments in ../ctx/studies/FOLDER/AMENDMENT_*.md frozen before this read take precedence over
       SEAL.txt where they say so; the named code's sha256 is checked before it runs (a mismatch is INCOMPLETE); the
       shipped amendment and its code sha are listed; the RESULT template carries "amendments_applied"; the pass-bar
       line defers to an amendment; with none shipped the rule stays and says "none"
  AM6  validate_blind: shipped [A1] -> applied [A1] or [] accepted and recorded (amendments_shipped / _applied);
       the key missing, not a list, or naming an amendment not shipped -> INVALID; none shipped -> absent, null or []
       accepted (recorded []), a name -> INVALID
  AM7  the real Dispatcher.blind_items: a due item whose amendment fails verification is REFUSED with ONE critical
       "A SEALED FILE CHANGED" push naming the amendment, not run, queue byte-identical; with a good amendment it is due
  AM8  the real finish path after the real kit: a PASS that lists amendments_applied [A1] -> DONE, the RESULT.json of
       record and the item's state name the amendment shipped and applied; a PASS without the key -> INVALID, queue
       untouched
  AM9  the real WS.38_20261123 folder (when present): AMENDMENT_A1.md verifies with design_a1.py named at its sha,
       and the folder is unchanged by the check
"""
import contextlib
import hashlib
import io
import json
import os
import shutil
import sys
import tarfile
import tempfile
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)
import study_dispatch as sd  # noqa: E402

FAILS, RAN = [], []
SB = tempfile.mkdtemp(prefix="check_amendments_")
ET = sd.ET
WS38 = "/home/ubuntu/reviews/studies/WS.38_20261123"


def _crashed(etype, exc, tb):
    import traceback
    traceback.print_exception(etype, exc, tb)
    shutil.rmtree(SB, ignore_errors=True)
    print("RED — crashed after %d checks (%s: %s); failed before it: %s"
          % (len(RAN), etype.__name__, str(exc)[:80], " ".join(FAILS) or "none"), flush=True)
    sys.exit(1)


sys.excepthook = _crashed


def ck(n, ok, msg=""):
    RAN.append(n)
    print(f"  {n:<4} {'PASS' if ok else 'FAIL'}  {msg}")
    if not ok:
        FAILS.append(n)


def w(p, s, mode=None):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if os.path.exists(p):
        os.chmod(p, 0o644)
    with open(p, "w") as fh:
        fh.write(s)
    if mode is not None:
        os.chmod(p, mode)


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def studies_dir():
    d = os.path.join(tempfile.mkdtemp(dir=SB), "reviews", "studies")
    os.makedirs(d)
    return d


FROZEN = '{"finalist": "B", "last_entry": "10:00"}\n'
SPAN = "2026-12-04..2026-12-18"
CODE = "# design_a1.py: the frozen design with the A1 control and cut clock\nprint('a1')\n"


def amendment_text(code_sha):
    return ("# WS.38 AMENDMENT A1: positive control and cut clock only\n\nFrozen 2026-12-28 23:02 UTC.\n\n"
            f"A1 code: `design_a1.py`, sha256 `{code_sha}`. It is a copy of design.py with only the changes below.\n")


def frozen_folder(studies, name="WS.38_20261123", amend=True, acked="2026-11-24T00:23:00-05:00"):
    d = os.path.join(studies, name)
    os.makedirs(d, exist_ok=True)
    seal = (f"SEALED_AT 2026-12-27T17:18:00Z\nSEALED_BY study_dispatch run sd20261227T0716, on control, before the "
            f"agent started\nITEM WS.38\nFROZEN_SHA256 {sha(FROZEN)} (FROZEN.control.json, acked {acked})\n"
            f"SPAN FORWARD {SPAN}\n--- the item as sealed ---\nbody\n")
    for f, t in (("SEAL.txt", seal), ("SEAL.control.txt", seal), ("FROZEN.json", FROZEN),
                 ("FROZEN.control.json", FROZEN), ("FROZEN.ack", f"FROZEN_RECEIVED {acked} {sha(FROZEN)}\n"),
                 ("RESULT.json", json.dumps({"window_ev": 1.0, "window_ci": [0, 2]})), ("design.py", "print(1)\n"),
                 ("README.md", "design report\n"), ("AMENDMENTS.txt", "2026-11-24 a crash fix\n")):
        w(os.path.join(d, f), t)
    if amend:
        w(os.path.join(d, "design_a1.py"), CODE, 0o444)
        at = amendment_text(sha(CODE))
        w(os.path.join(d, "AMENDMENT_A1.md"), at, 0o444)
        w(os.path.join(d, "AMENDMENT_A1.sha256"), f"{sha(at)}  AMENDMENT_A1.md\n", 0o444)
    return d


def snap(*roots):
    out = {}
    for r in roots:
        for dp, _dn, fn in os.walk(r):
            for f in fn:
                p = os.path.join(dp, f)
                out[p] = (open(p, "rb").read(), os.stat(p).st_mtime_ns)
    return out


def item_block(iid, folder, span=SPAN):
    return (f"### {iid} — a study\n- Status: FORWARD to {span.split('..')[1]} — x ({folder})\n- Setup: PARK\n"
            f"- Days: Sealed {span}\n- Sealed span: FORWARD {span} (10 sessions)\n"
            f"- Pass bar (written now): EV above 0.\n- Run budget: up to 3 hours\n\n---\n")


def queue(*blocks):
    return "# queue\n\n## HOW AN ITEM IS RUN\nrules\n\n## QUEUE\n\n" + "".join(blocks) + "\n## DONE\n"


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

    def ssh(self, ip, cmd, timeout=120):
        return (1, "", "no box in the gate") if "tar czf" in cmd else (0, "CLEAN_DONE\n", "")


def dispatcher(q, studies, t):
    ops = Ops(t)
    d = sd.Dispatcher(ops, t.replace(hour=23), tempfile.mkdtemp(dir=SB), queue_path=q,
                      claims_dir=tempfile.mkdtemp(dir=SB), studies=studies, run_id="sdtest")
    return d, ops


def blind_dest(folder, res, dest):
    os.makedirs(dest, exist_ok=True)
    for src, dst in (("SEAL.control.txt", "SEAL.txt"), ("SEAL.control.txt", "SEAL.control.txt"),
                     ("FROZEN.control.json", "FROZEN.json"), ("FROZEN.ack", "FROZEN.ack")):
        shutil.copyfile(os.path.join(folder, src), os.path.join(dest, dst))
    w(os.path.join(dest, "RESULT.json"), json.dumps(res))
    return dest


SESS = None


def pass_result(**kw):
    r = {"id": "WS.38", "n": 35, "ev": 12.5, "ci": [1.0, 20.0], "sessions_scored": list(SESS), "fees_per_trade": 4.88,
         "verdict": "PASS", "outcome": "TUNE", "short_of": "", "positive_control": "A reproduced exactly",
         "one_line": "B beats A.", "recommendation": "last entry 10:00", "data_gaps": []}
    r.update(kw)
    return r


def main():
    global SESS
    SESS = sd._seal_span_mod().sessions_between("2026-12-04", "2026-12-18")
    T = datetime(2026, 12, 28, 23, 30, tzinfo=ET)

    # AM1
    st1 = studies_dir()
    f1 = frozen_folder(st1)
    g1 = sd.blind_amendments(f1)
    f1b = frozen_folder(studies_dir(), amend=False)
    g1b = sd.blind_amendments(f1b)
    at = open(os.path.join(f1, "AMENDMENT_A1.md")).read()
    ck("AM1", g1[0] is True and len(g1[2]) == 1 and g1[2][0]["name"] == "AMENDMENT_A1.md" and g1[2][0]["sha"] == sha(at)
       and g1[2][0]["sha_file"] == "AMENDMENT_A1.sha256" and g1[2][0]["code"] == [("design_a1.py", sha(CODE))]
       and g1b == (True, "ok", []), f"{g1}; none -> {g1b}")

    # AM2
    got2 = {}
    for case in ("md_edited", "no_sha_file", "orphan", "other_name", "no_sha", "code_missing", "code_edited"):
        f = frozen_folder(studies_dir())
        if case == "md_edited":
            w(os.path.join(f, "AMENDMENT_A1.md"), at + "\nedited after the freeze\n")
        elif case == "no_sha_file":
            os.remove(os.path.join(f, "AMENDMENT_A1.sha256"))
        elif case == "orphan":
            w(os.path.join(f, "AMENDMENT_A2.sha256"), f"{sha('x')}  AMENDMENT_A2.md\n")
        elif case == "other_name":
            w(os.path.join(f, "AMENDMENT_A1.sha256"), f"{sha(at)}  AMENDMENT_A9.md\n")
        elif case == "no_sha":
            w(os.path.join(f, "AMENDMENT_A1.sha256"), "not a sha\n")
        elif case == "code_missing":
            os.chmod(os.path.join(f, "design_a1.py"), 0o644)
            os.remove(os.path.join(f, "design_a1.py"))
        elif case == "code_edited":
            w(os.path.join(f, "design_a1.py"), CODE + "print('changed')\n")
        got2[case] = sd.blind_amendments(f)
    want2 = {"md_edited": "does not match", "no_sha_file": "cannot be verified", "orphan": "AMENDMENT_A2.sha256 has no",
             "other_name": "names AMENDMENT_A9.md", "no_sha": "holds no sha256", "code_missing": "not in the frozen folder",
             "code_edited": "names design_a1.py"}
    ck("AM2", all(got2[k][0] is False and got2[k][2] == [] and want2[k] in got2[k][1] for k in want2),
       f"{ {k: v[:2] for k, v in got2.items()} }")

    # AM3
    st3 = studies_dir()
    f3 = frozen_folder(st3)
    it3 = {"id": "WS.38", "title": "t", "text": "x", "blind": {"start": "2026-12-04", "end": "2026-12-18"}}
    kd = os.path.join(SB, "kit3")
    _cap = sd.CTX_TOTAL_MAX
    sd.CTX_TOTAL_MAX = 0
    try:
        tgz = sd.build_blind_kit(it3, f3, "sdtest", "b", 60, kd, st3)
    finally:
        sd.CTX_TOTAL_MAX = _cap
    with tarfile.open(tgz) as t:
        mem = {m.name: (t.extractfile(m).read() if m.isfile() else None, m.mode) for m in t.getmembers()}
    base = "WS.38/ctx/studies/WS.38_20261123/"
    shipped = {f: mem.get(base + f) for f in ("AMENDMENT_A1.md", "AMENDMENT_A1.sha256", "design_a1.py")}
    work = sorted(k.split("/work/", 1)[1] for k in mem if "/work/" in k and mem[k][0] is not None)
    ck("AM3", all(v is not None and v[0] == open(os.path.join(f3, k), "rb").read() and not v[1] & 0o222
                  for k, v in shipped.items())
       and work == ["FROZEN.ack", "FROZEN.json", "SEAL.txt"] and it3["blind"].get("amendments") == ["AMENDMENT_A1.md"],
       f"shipped {[k for k, v in shipped.items() if v]}; work {work}; blind {it3['blind'].get('amendments')}")
    brief3 = mem["WS.38/brief.txt"][0].decode()

    # AM4
    st4 = studies_dir()
    f4 = frozen_folder(st4)
    w(os.path.join(f4, "AMENDMENT_A1.md"), at + "x")
    kd4 = os.path.join(SB, "kit4")
    raised = None
    try:
        sd.build_blind_kit(dict(it3, blind={"start": "2026-12-04", "end": "2026-12-18"}), f4, "sdtest", "b", 60, kd4, st4)
    except RuntimeError as e:
        raised = str(e)
    ck("AM4", raised is not None and raised.startswith("AMENDMENT REFUSED") and not os.path.exists(kd4 + ".tar.gz"),
       f"raised {raised!r}; tar {os.path.exists(kd4 + '.tar.gz')}")

    # AM5
    it5 = {"id": "WS.41", "title": "t", "text": "x", "blind": {"start": "2026-12-04", "end": "2026-12-18"}}
    f5 = frozen_folder(studies_dir(), name="WS.41_20261124", amend=False)
    tg5 = sd.build_blind_kit(it5, f5, "sdtest", "b", 60, os.path.join(SB, "kit5"), os.path.dirname(f5))
    with tarfile.open(tg5) as t:
        brief5 = t.extractfile("WS.41/brief.txt").read().decode()
    flat3, flat5 = " ".join(brief3.split()), " ".join(brief5.split())
    rule = ("an amendment in ../ctx/studies/WS.38_20261123/AMENDMENT_*.md that was frozen before this read takes "
            "precedence over SEAL.txt where it says so")
    ck("AM5", rule in flat3 and "check its sha256 (sha256sum) against the one the amendment gives" in flat3
       and '"verdict": "INCOMPLETE"' in flat3
       and f"../ctx/studies/WS.38_20261123/AMENDMENT_A1.md (sha256 {sha(at)}" in flat3
       and f"code design_a1.py sha256 {sha(CODE)}" in flat3
       and '"amendments_applied": ["AMENDMENT_....md", ...]' in flat3
       and "exactly as SEAL.txt writes them, except where a pre-registered amendment above says otherwise" in flat3
       and "Shipped with this read: none." in flat5 and "takes precedence over SEAL.txt" in flat5
       and "AMENDMENT_A1" not in flat5,
       "rule %s; listed %s; none-brief %s" % (rule in flat3, "AMENDMENT_A1.md (sha256" in flat3,
                                               "Shipped with this read: none." in flat5))

    # AM6
    st6 = studies_dir()
    f6 = frozen_folder(st6)
    S6, F6 = sd.file_sha(os.path.join(f6, "SEAL.control.txt")), sd.file_sha(os.path.join(f6, "FROZEN.control.json"))
    sp6 = {"start": "2026-12-04", "end": "2026-12-18"}
    pr6 = {"result_at": "2026-12-28T23:00:00-05:00", "launched_at": "2026-12-28T22:00:00-05:00"}
    A1 = ["AMENDMENT_A1.md"]
    got6 = {}
    for name, shipped6, edit in (("a1", A1, {"amendments_applied": A1}), ("a1_none_used", A1, {"amendments_applied": []}),
                                 ("a1_missing", A1, None), ("a1_str", A1, {"amendments_applied": "AMENDMENT_A1.md"}),
                                 ("a1_unknown", A1, {"amendments_applied": ["AMENDMENT_A2.md"]}),
                                 ("none_absent", None, None), ("none_null", [], {"amendments_applied": None}),
                                 ("none_empty", [], {"amendments_applied": []}),
                                 ("none_named", [], {"amendments_applied": A1})):
        r = pass_result(**(edit or {}))
        ok, why, res = sd.validate_blind(blind_dest(f6, r, tempfile.mkdtemp(dir=SB)), S6, F6, sp6, pr6, shipped6)
        got6[name] = (ok, why, (res or {}).get("amendments_shipped"), (res or {}).get("amendments_applied"))
    ck("AM6", got6["a1"] == (True, "ok", A1, A1) and got6["a1_none_used"] == (True, "ok", A1, [])
       and all(got6[k][0] is False for k in ("a1_missing", "a1_str", "a1_unknown", "none_named"))
       and "does not list the amendments" in got6["a1_missing"][1] and "not shipped" in got6["a1_unknown"][1]
       and all(got6[k] == (True, "ok", [], []) for k in ("none_absent", "none_null", "none_empty")),
       f"{got6}")

    # AM7
    st7 = studies_dir()
    f7 = frozen_folder(st7)
    w(os.path.join(f7, "AMENDMENT_A1.md"), at + "edited\n")
    q7 = os.path.join(SB, "q7.md")
    w(q7, queue(item_block("WS.38", f"{st7}/WS.38_20261123")))
    b7 = snap(st7, q7)
    d7, ops7 = dispatcher(q7, st7, T)
    with contextlib.redirect_stdout(io.StringIO()):
        due7 = d7.blind_items(sd.parse_queue(open(q7).read()))
    st7s = d7.state["items"].get("WS.38", {}).get("status", "")
    st7g = studies_dir()
    frozen_folder(st7g)
    q7g = os.path.join(SB, "q7g.md")
    w(q7g, queue(item_block("WS.38", f"{st7g}/WS.38_20261123")))
    d7g, ops7g = dispatcher(q7g, st7g, T)
    with contextlib.redirect_stdout(io.StringIO()):
        due7g = d7g.blind_items(sd.parse_queue(open(q7g).read()))
    ck("AM7", due7 == [] and st7s.startswith("REFUSED (amendment: amendment AMENDMENT_A1.md") and len(ops7.alerts) == 1
       and ops7.alerts[0][0] == "critical" and "A SEALED FILE CHANGED" in ops7.alerts[0][1]
       and "AMENDMENT_A1.md" in ops7.alerts[0][1] and snap(st7, q7) == b7
       and [x["id"] for x in due7g] == ["WS.38"] and not ops7g.alerts,
       f"tampered: due {[x['id'] for x in due7]} status {st7s[:90]!r} alerts {len(ops7.alerts)}; good: "
       f"{[x['id'] for x in due7g]}")

    # AM8
    r8 = {}
    for case, res in (("applied", pass_result(amendments_applied=A1)), ("missing", pass_result())):
        st8 = studies_dir()
        f8 = frozen_folder(st8)
        q8 = os.path.join(SB, f"q8_{case}.md")
        w(q8, queue(item_block("WS.38", f"{st8}/WS.38_20261123")))
        d8, ops8 = dispatcher(q8, st8, T)
        with contextlib.redirect_stdout(io.StringIO()):
            due8 = d8.blind_items(sd.parse_queue(open(q8).read()))
        if len(due8) != 1:
            r8[case] = {"due": [x["id"] for x in due8]}
            continue
        it8 = due8[0]
        sd.build_blind_kit(it8, f8, "sdtest", "b", 60, os.path.join(SB, f"kit8_{case}"), st8)
        dest = d8.dest("WS.38")
        blind_dest(f8, res, dest)
        q8b = open(q8).read()
        a8 = {"item": it8, "ip": "10.0.0.1", "seal_sha": sd.file_sha(os.path.join(f8, "SEAL.control.txt")),
              "proof": {"result_at": "2026-12-28T23:20:00-05:00", "launched_at": "2026-12-28T22:00:00-05:00"}}
        with contextlib.redirect_stdout(io.StringIO()):
            d8.finish("CVX", a8, False)
        rj = json.load(open(os.path.join(dest, "RESULT.json")))
        stt = d8.state["items"]["WS.38"]
        r8[case] = {"status": stt.get("status", ""), "am": stt.get("amendments"), "shipped": rj.get("amendments_shipped"),
                    "applied": rj.get("amendments_applied"), "q_same": open(q8).read() == q8b,
                    "q_status": next(x for x in sd.parse_queue(open(q8).read()) if x["id"] == "WS.38")["status"]}
    a, m = r8.get("applied", {}), r8.get("missing", {})
    ck("AM8", a.get("status") == "DONE" and a.get("shipped") == A1 and a.get("applied") == A1
       and a.get("am") == {"shipped": A1, "applied": A1} and str(a.get("q_status", "")).startswith("DONE 2026-12-28 — PASS")
       and str(m.get("status", "")).startswith("INVALID") and "does not list the amendments" in m.get("status", "")
       and m.get("q_same") is True,
       f"{r8}")

    # AM9
    if os.path.isdir(WS38):
        b9 = snap(WS38)
        g9 = sd.blind_amendments(WS38)
        names = [x["name"] for x in g9[2]]
        code = [c for x in g9[2] for c in x["code"]]
        ok9 = (g9[0] is True and "AMENDMENT_A1.md" in names and any(f == "design_a1.py" for f, _s in code)
               and all(sd.file_sha(os.path.join(WS38, f)) == s for f, s in code) and snap(WS38) == b9)
        ck("AM9", ok9, f"WS.38: {g9[:2]} {names} {[(f, s[:12]) for f, s in code]}")
    else:
        ck("AM9", True, "no WS.38_20261123 on this host (not control); skipped")


if __name__ == "__main__":
    try:
        main()
    finally:
        shutil.rmtree(SB, ignore_errors=True)
    if FAILS:
        print(f"RED — {len(FAILS)} failed: {' '.join(FAILS)}")
        sys.exit(1)
    print(f"GREEN — a pre-registered amendment ships with its forward blind read only when its sha256, its .sha256 and "
          f"its named code verify, the brief makes it take precedence over SEAL.txt where it says so, and the RESULT "
          f"records what was applied ({len(RAN)} checks)")
