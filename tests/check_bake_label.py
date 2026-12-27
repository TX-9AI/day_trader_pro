#!/usr/bin/env python3
"""
day_trader_pro/tests/check_bake_label.py  v1.0
v1.0  2026-12-26  dtp r624 / MENU.2 — new. dtp r621 (DEPLOY.1, wake_and_bake v1.13) made `wake_and_bake.py --bake-only`
      refuse from the 09:15 wake to the close on a trading day unless --live-fault, but the operator menu still read
      "Bake only (sync, no restart - RTH-safe)" and the module help still said "Safe to run inside RTH". Every reader
      of the bake mode now says what it does. Read only: the menu inventory (tools/menu_extract.py), sources, no box.
  BL1  the menu item whose command runs `wake_and_bake.py --bake-only` (the rendered inventory) is labelled "refused
       09:15-close" and says no "RTH-safe" / "RTH safe"; exactly one such item; docs/MENU_INVENTORY.tsv carries the label
  BL2  its registry function exists once in menu_functions.sh, runs `wake_and_bake.py --bake-only`, and neither its
       id nor its comment says "rth_safe" / "RTH-safe"; no shell file names the old id
  BL3  the label is TRUE: deploy_window opens at 09:15 and wake_and_bake's window guard covers the bake mode
  BL4  wake_and_bake's module help no longer says bake is "Safe to run inside RTH" (only inside its struck CORRECTION),
       and its --bake-only argparse help says refused 09:15-close
  BL5  README's devtools row does not call bake-only "RTH-safe"
BORN RED on 6a66c6b (r621): the label, the function id, the module help and README still say RTH-safe (BL1 BL2 BL4 BL5).
"""
import glob
import os
import re
import subprocess
import sys
from datetime import time as dtime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
FAILS, RAN = [], []
RTH_SAFE = re.compile(r"RTH[- _]safe", re.I)


def ck(n, ok, msg=""):
    RAN.append(n)
    print(f"  {n:<4} {'PASS' if ok else 'FAIL'}  {msg[:400]}")
    if not ok:
        FAILS.append(n)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


try:
    inv = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "menu_extract.py"), "--inventory"], cwd=ROOT,
                         capture_output=True, text=True, timeout=60).stdout
    bake = [ln.split("\t") for ln in inv.splitlines() if ln.count("\t") >= 2 and "wake_and_bake.py --bake-only" in ln]
    lab = bake[0][1] if len(bake) == 1 else None
    doc = [ln.split("\t") for ln in read("docs/MENU_INVENTORY.tsv").splitlines() if "wake_and_bake.py --bake-only" in ln]
    ck("BL1", lab is not None and "refused 09:15-close" in lab and not RTH_SAFE.search(lab)
       and len(doc) == 1 and doc[0][1] == lab, "items %r docs/MENU_INVENTORY.tsv %r" % ([b[1] for b in bake],
                                                                                    [d[1] for d in doc]))

    reg = read("menu_registry.sh")
    fun = read("menu_functions.sh")
    row = [ln for ln in reg.splitlines() if ln.strip().startswith('"ITEM|Bake only')]
    fid = row[0].strip().strip('"').split("|")[2] if len(row) == 1 else ""
    m = re.search(r"\n(#[^\n]*)\n%s\(\) \{\n([^}]*)\}" % re.escape(fid), fun) if fid else None
    old = [p for p in glob.glob(os.path.join(ROOT, "*.sh")) + glob.glob(os.path.join(ROOT, "tools", "*.sh"))
           if "mi_bake_only_sync_no_restart_rth_safe()" in open(p, encoding="utf-8").read()
           or '|mi_bake_only_sync_no_restart_rth_safe"' in open(p, encoding="utf-8").read()]
    ck("BL2", bool(fid) and fun.count("\n%s() {" % fid) == 1 and m is not None
       and "wake_and_bake.py --bake-only" in m.group(2) and "rth_safe" not in fid and not RTH_SAFE.search(m.group(1))
       and not old, "id %r comment %r old-id files %r" % (fid, m.group(1) if m else None, old))

    import deploy_window as DW
    wab = read("wake_and_bake.py")
    ck("BL3", DW.WAKE == dtime(9, 15) and re.search(r'if mode in \("full", "bake"\) and not dry', wab) is not None,
       "WAKE %s" % getattr(DW, "WAKE", None))

    modes = wab.split("Modes:", 1)[1].split("--leave-running", 1)[0] if "Modes:" in wab else ""
    bake_help = re.search(r'add_argument\("--bake-only".*?help=((?:\s*"[^"]*")+)\)', wab, re.S)
    hs = "".join(re.findall(r'"([^"]*)"', bake_help.group(1))) if bake_help else ""
    ck("BL4", "restart. Safe to run inside RTH" not in modes and "until a later restart. Safe" not in modes
       and "REFUSED" in modes and "refused 09:15-close" in hs, "help %r" % hs)

    readme = read("README.md")
    dev = [ln for ln in readme.splitlines() if ln.startswith("| `devtools.sh`")]
    ck("BL5", len(dev) == 1 and "bake-only" in dev[0] and not RTH_SAFE.search(dev[0].split("bake-only", 1)[1][:60]),
       dev[0][:200] if dev else "no devtools row")
except Exception as exc:                                                    # noqa: BLE001
    ck("CRASH", False, "%s: %s" % (type(exc).__name__, exc))

print()
if FAILS:
    print("RED — %d failed: %s" % (len(FAILS), " ".join(FAILS)))
    sys.exit(1)
print("GREEN — the bake-only menu item, its function and its help say it is refused 09:15-close (%d checks)" % len(RAN))
