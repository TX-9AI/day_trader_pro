# day_trader_pro/instance_registry.py — v0.4.0
# v0.4.0 (2026-12-05) — dtp r599 / WAKE.1. THE TAG IS THE ROSTER, AND A BLIND DISCOVERY WAKES THE LAST ROSTER IT SAW.
#   The operator, 2026-12-04: "No floor. No discretionary. Every tagged instance wakes & trades." (REC-20261204-5.)
#   discover_fleet() now writes every non-empty result to data/last_tagged_fleet.json (tmp + os.replace; best effort,
#   never raises; skipped under MOCK and under a test runner unless DTP_LAST_FLEET_PATH names the file). NEW roster()
#   is the one rule for "which boxes": the tagged fleet; if discovery raises or returns nothing, the LAST KNOWN tagged
#   set from that file (source last_known); if there is no such file, config.UNIVERSE (source universe). Never a subset
#   and never a floor. discover() with no list and fleet_members() follow it (they fell straight back to UNIVERSE), so
#   the wake (orchestrator), wake_and_bake and every other reader of "which boxes exist" answer the same way; the
#   fallback is printed every time ("falling back to ..."). Gate tests/check_wake_roster.py.
# v0.3.0 (2026-10-25) — dtp r509 / OPS.74. "Instance map" (devtools 1) READS EC2
#   LIVE. It printed data/instance_map.json - the cache only Reconcile (2) and
#   Swap (3) write - so its STATE column was whatever AWS said at the last
#   Reconcile: on 2026-10-25 it showed all fourteen boxes "stopped" (saved
#   10-04) while Fleet ping (8) reached 14/14. The operator: "why would option 1
#   give a status if it isn't actually checking if they're up or not?"; "I
#   always assumed it was checking live, anything other than that makes no
#   sense". show now asks EC2 (describe_by_tag, read-only) and prints the live
#   state; it compares the live IDs with the cache and FLAGS drift (+ not in
#   the map, ~ ID changed, - not in EC2) without writing it - Reconcile still
#   accepts; a pin's state is read live by its instance ID. Only when EC2
#   cannot be read does it print the cache, headed CACHED with its age, never
#   as if live. Pinned by tests/check_instance_map_live.py.
# v0.2.0 (2026-10-03) — r457 / OPS.64. THE FLEET IS THE INSTANCE MAP, FOR EVERY
#   READER. Operator: *"How can we reroute all those non-automatic tasks to also
#   consult the instance map so it truly is completely automatic?"* `discover()`
#   with NO symbol list now means the tagged fleet (discover_fleet), and
#   `fleet_members()` is the one answer to "which boxes exist". config.UNIVERSE
#   is the FALLBACK, used only when the map cannot be read or reads empty, and
#   that fallback is PRINTED every time — never silent. Every caller that passed
#   config.UNIVERSE now passes nothing, so untagging a box removes it from the
#   backfill, harvest, standings, the shutdown sweep and wake_and_bake's count
#   with no list edit. Pinned by tests/check_fleet_from_map.py.
# v0.1.1 (2026-09-24) — r423 / OPS.47. ADD `discover_fleet()`: the map with no
#   symbol list handed in. `discover(symbols)` survives for callers that want a
#   named subset; the morning wake and the close both use the new one so they
#   cannot disagree about who is out there. Operator pins still outrank
#   discovery, unchanged — a pin is an operator decision and a tag is not.
"""
Maps trading symbols -> EC2 instance IDs by reading the fleet's tag "Name".

The control server never hardcodes instance IDs. Every run it can rediscover
the fleet from tags. A local cache (data/instance_map.json) records the last
known-good mapping so we can:
  - detect drift (an instance ID changed => you retired/replaced a box), and
  - resolve quickly without a describe call on the hot path if desired.

Manual override ("swap"): if discovery is ever ambiguous, or you want to pin a
symbol to a specific instance ID, mark it pinned. Pinned entries are never
overwritten by discovery.

CLI:
    python instance_registry.py show
    python instance_registry.py reconcile
    python instance_registry.py swap
"""

import json
import os
import sys
from datetime import datetime, timezone

import config
import ec2ops


# --------------------------------------------------------------------------
# Cache load/save
# --------------------------------------------------------------------------
def load_map():
    try:
        with open(config.INSTANCE_MAP_PATH, "r") as fh:
            return json.load(fh)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"instances": {}, "updated_at": None}


def save_map(m):
    os.makedirs(config.DATA_DIR, exist_ok=True)
    m["updated_at"] = datetime.now(timezone.utc).isoformat()
    with open(config.INSTANCE_MAP_PATH, "w") as fh:
        json.dump(m, fh, indent=2)


# --------------------------------------------------------------------------
# Discovery
# --------------------------------------------------------------------------
def discover_fleet():
    """The live fleet, DISCOVERED BY TAG. -> {symbol: {...}}.

    🔑 r423 — the counterpart to `discover()`, which resolves a LIST. This asks
    AWS what carries `config.FLEET_TAG_KEY=FLEET_TAG_VALUE` and returns that.
    Pinned cache entries still win, so a hand-pinned replacement instance is
    honoured exactly as it is in `discover()`.
    ⚠️ A BOX WITH THE TAG BUT NO Name TAG IS SKIPPED BY ec2ops, because the
    symbol IS the Name and an unnamed box cannot be addressed.
    """
    cache = load_map()
    pinned = {s: r for s, r in cache["instances"].items() if r.get("pinned")}
    found = ec2ops.describe_by_tag()
    for sym, rec in pinned.items():
        found[sym] = rec                 # a pin outranks discovery
    if found and not _pins_only(found):
        save_last_fleet(found)           # r599: the roster a blind morning falls back to
    return found


def _pins_only(fleet):
    """True when every box came from a hand pin, i.e. the tag query itself named nothing."""
    return bool(fleet) and all((r or {}).get("pinned") for r in fleet.values())


# --------------------------------------------------------------------------
# r599 / WAKE.1 — the last known tagged roster
# --------------------------------------------------------------------------
LAST_FLEET_NAME = "last_tagged_fleet.json"


def last_fleet_path():
    """data/last_tagged_fleet.json, or DTP_LAST_FLEET_PATH. None under MOCK or a test runner with no explicit path:
    a mocked or faked discovery must never become the roster a real morning falls back to, and a gate must never
    read the live file."""
    p = os.environ.get("DTP_LAST_FLEET_PATH")
    if p:
        return p
    if getattr(config, "MOCK_AWS", False):
        return None
    try:
        import notify
        if notify._in_test():
            return None
    except Exception:                                            # noqa: BLE001
        pass
    return os.path.join(config.DATA_DIR, LAST_FLEET_NAME)


def save_last_fleet(fleet, path=None):
    """Write {saved_at, tag, boxes: {sym: {instance_id}}} atomically. -> the path written, or None. Never raises."""
    path = path or last_fleet_path()
    if not path or not fleet:
        return None
    try:
        boxes = {str(s): {"instance_id": (r or {}).get("instance_id")} for s, r in sorted(fleet.items())}
        body = {"saved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "tag": f"{config.FLEET_TAG_KEY}={config.FLEET_TAG_VALUE}", "boxes": boxes}
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        tmp = f"{path}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(body, fh, indent=1, sort_keys=True)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
        return path
    except Exception as exc:                                     # noqa: BLE001
        print(f"  [fleet] could not save the last known roster ({type(exc).__name__})")
        return None


def load_last_fleet(path=None):
    """-> {"saved_at": str, "boxes": {sym: {"instance_id": ...}}} or None (absent, unreadable or empty)."""
    path = path or last_fleet_path()
    if not path:
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            body = json.load(fh)
        boxes = body.get("boxes") or {}
        if not isinstance(boxes, dict) or not boxes:
            return None
        return {"saved_at": str(body.get("saved_at") or "?"),
                "boxes": {str(s): dict(r or {}) for s, r in boxes.items()}}
    except (OSError, ValueError, AttributeError, TypeError):
        return None


def roster():
    """THE ROSTER (r599 / WAKE.1): the operator's "Every tagged instance wakes & trades".
    -> {"fleet": {sym: rec}, "source": "tag" | "last_known" | "universe", "why": str, "saved_at": str | None}

      tag         discovery answered: the tagged fleet (pins included), saved as the new last known roster.
      last_known  discovery raised or returned nothing: the last tagged set it saw (records carry the saved
                  instance_id, state "unknown"). The caller pages.
      universe    the same, and no last known file: config.UNIVERSE. The caller pages.
    Never a subset of the roster and never a floor. Never raises."""
    pins = {}
    try:
        fleet = discover_fleet()
        why = "" if fleet else "returned no tagged boxes"
        if _pins_only(fleet):            # the tag named nothing; a pin alone is not the roster
            pins, fleet, why = fleet, {}, "returned no tagged boxes (only hand-pinned ones)"
    except Exception as exc:                                     # noqa: BLE001
        fleet, why = {}, f"failed ({type(exc).__name__}: {str(exc)[:120]})"
    if fleet:
        return {"fleet": fleet, "source": "tag", "why": "", "saved_at": None}
    last = load_last_fleet()
    if last:
        out = {s: {"instance_id": r.get("instance_id"), "state": "unknown", "pinned": False}
               for s, r in sorted(last["boxes"].items())}
        out.update(pins)                 # a pin still outranks the saved id
        return {"fleet": out, "source": "last_known", "why": why, "saved_at": last["saved_at"]}
    out = {s: {} for s in config.UNIVERSE}
    out.update(pins)
    return {"fleet": out, "source": "universe", "why": why, "saved_at": None}


def roster_note(r):
    """One line naming a non-tag roster: what failed and what is used instead ("" for the tag)."""
    if r["source"] == "tag":
        return ""
    if r["source"] == "last_known":
        return (f"fleet discovery {r['why']}; falling back to the LAST KNOWN tagged roster "
                f"({len(r['fleet'])}, saved {r['saved_at']})")
    return (f"fleet discovery {r['why']} and there is no last known roster; falling back to "
            f"config.UNIVERSE ({len(r['fleet'])})")


def discover(symbols=None):
    """
    Query EC2 for the given symbols (default: the roster, r599) and return a
    fresh {symbol: {"instance_id","state"}} dict. Pinned entries from the
    cache are preserved and take precedence over discovery.
    """
    if not symbols:
        r = roster()                     # r599: tag -> last known roster -> config.UNIVERSE
        if r["source"] == "tag":
            return r["fleet"], {}
        print(f"  [fleet] {roster_note(r)}")
        symbols = sorted(r["fleet"])
    cache = load_map()
    pinned = {s: r for s, r in cache["instances"].items() if r.get("pinned")}

    to_discover = [s for s in symbols if s not in pinned]
    discovered = ec2ops.describe_by_names(to_discover)
    ambiguous = discovered.pop("_ambiguous", {})

    result = {}
    for s in symbols:
        if s in pinned:
            result[s] = pinned[s]
        elif s in discovered:
            rec = discovered[s]
            rec["pinned"] = False
            if s in ambiguous:
                rec["ambiguous_candidates"] = ambiguous[s]
            result[s] = rec
    return result, ambiguous


def fleet_members():
    """Which boxes exist — the roster (r599): the tagged fleet, else the last known tagged roster, else
    config.UNIVERSE (the fallback is printed when used). Sorted."""
    r = roster()
    if r["source"] != "tag":
        print(f"  [fleet] {roster_note(r)}")
    return sorted(r["fleet"])


def resolve(symbols):
    """
    Return {symbol: instance_id} for symbols we can map, plus a list of any
    symbols that could not be resolved (missing tag / terminated only).
    """
    mapping, _ = discover(symbols)
    resolved = {s: r["instance_id"] for s, r in mapping.items()}
    missing = [s for s in symbols if s not in resolved]
    return resolved, missing


def reconcile():
    """
    Rediscover the full universe, diff against the cache, persist, and return
    a human-readable summary of changes.
    """
    cache = load_map()
    old = cache["instances"]
    fresh, ambiguous = discover()        # r457: the map, not the list

    added, changed, removed = [], [], []
    for s, rec in fresh.items():
        if s not in old:
            added.append((s, rec["instance_id"]))
        elif old[s].get("instance_id") != rec["instance_id"]:
            changed.append((s, old[s].get("instance_id"), rec["instance_id"]))
    for s in old:
        if s not in fresh and not old[s].get("pinned"):
            removed.append((s, old[s].get("instance_id")))

    # Preserve pinned entries verbatim; merge the rest.
    merged = {s: r for s, r in old.items() if r.get("pinned")}
    merged.update(fresh)
    save_map({"instances": merged, "updated_at": None})
    return {"added": added, "changed": changed, "removed": removed,
            "ambiguous": ambiguous}


def swap(symbol, new_instance_id, pin=True):
    """
    Manually point a symbol's tag at a specific instance ID. Keeps the tag
    Name the same (the symbol key is unchanged). Pinned by default so future
    discovery won't override it.
    """
    cache = load_map()
    cache["instances"][symbol] = {
        "instance_id": new_instance_id,
        "state": "unknown",
        "pinned": pin,
    }
    save_map(cache)


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def _age(iso):
    """'3d 4h' / '2h 5m' / '7m' since an ISO time, or 'unknown age'."""
    try:
        then = datetime.fromisoformat(iso)
    except (TypeError, ValueError):
        return "unknown age"
    if then.tzinfo is None:
        then = then.replace(tzinfo=timezone.utc)
    mins = max(0, int((datetime.now(timezone.utc) - then).total_seconds() // 60))
    d, h, m = mins // 1440, (mins % 1440) // 60, mins % 60
    if d:
        return f"{d}d {h}h"
    return f"{h}h {m}m" if h else f"{m}m"


def _cmd_show():
    """The fleet AS EC2 HOLDS IT NOW (r509). The cache is consulted for pins
    and for drift; its saved state is printed only when EC2 cannot be read,
    and then headed CACHED with its age."""
    cache = load_map()
    saved = cache.get("instances", {})
    try:
        live = ec2ops.describe_by_tag()
    except Exception as exc:                                     # noqa: BLE001
        live, why = None, type(exc).__name__
    if live is None:
        print(f"⚠️ EC2 could not be read ({why}) — showing the CACHED map, "
              f"saved {_age(cache.get('updated_at'))} ago; its STATE is NOT "
              f"live (8 pings the boxes)")
        if not saved:
            print("Instance map is empty. Run 'reconcile' to populate it.")
            return
        print(f"{'SYMBOL':<8}{'INSTANCE ID':<26}{'CACHED':<10}PINNED")
        for s in sorted(saved):
            r = saved[s]
            pin = "yes" if r.get("pinned") else ""
            print(f"{s:<8}{r.get('instance_id',''):<26}"
                  f"{r.get('state','?'):<10}{pin}")
        return

    by_id = {r.get("instance_id"): r for r in live.values()}
    rows, drift = {}, []
    for s, r in live.items():
        rows[s] = (r.get("instance_id", ""), r.get("state", "?"), "")
    for s, r in saved.items():
        if r.get("pinned"):
            iid = r.get("instance_id", "")
            st = by_id.get(iid, {}).get("state", "untagged?")
            rows[s] = (iid, st, "yes")
    for s in sorted(rows):
        old = saved.get(s)
        if old is None:
            drift.append(f"  + {s:<8} in EC2, not in the map")
        elif not old.get("pinned") and old.get("instance_id") != rows[s][0]:
            drift.append(f"  ~ {s:<8} map has {old.get('instance_id')}, "
                         f"EC2 has {rows[s][0]}")
    for s in sorted(saved):
        if s not in rows:
            drift.append(f"  - {s:<8} in the map ({saved[s].get('instance_id')}), "
                         f"not in EC2")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    print(f"Instance map  (LIVE from EC2 at {now})")
    print(f"{'SYMBOL':<8}{'INSTANCE ID':<26}{'STATE':<10}PINNED")
    for s in sorted(rows):
        iid, st, pin = rows[s]
        print(f"{s:<8}{iid:<26}{st:<10}{pin}")
    up = sum(1 for r in rows.values() if r[1] == "running")
    print(f"\n{up}/{len(rows)} running")
    if drift:
        print("Map drift (run 2, Reconcile, to accept):")
        for line in drift:
            print(line)


def _cmd_reconcile():
    if config.MOCK_AWS:
        print("[MOCK] scanning synthetic fleet by tag Name...")
    else:
        print(f"Scanning EC2 in {config.REGION} by tag Name...")
    d = reconcile()
    for s, iid in d["added"]:
        print(f"  + {s:<8} discovered  {iid}")
    for s, old, new in d["changed"]:
        print(f"  ~ {s:<8} changed     {old} -> {new}  (retired/replaced?)")
    for s, iid in d["removed"]:
        print(f"  - {s:<8} no live instance found  (was {iid})")
    if d["ambiguous"]:
        print("  ! AMBIGUOUS (multiple live instances share a tag):")
        for s, cands in d["ambiguous"].items():
            print(f"      {s}: {cands}  -> use 'swap' to pin one")
    if not any([d["added"], d["changed"], d["removed"], d["ambiguous"]]):
        print("  (no changes)")


def _cmd_swap():
    symbol = input("Which server to edit (tag Name, e.g. NVDA): ").strip().upper()
    if not symbol:
        print("Aborted.")
        return
    cache = load_map()
    current = cache["instances"].get(symbol, {}).get("instance_id", "(none)")
    print(f"Current instance ID for {symbol}: {current}")
    new_id = input("New instance ID: ").strip()
    if not new_id:
        print("Aborted.")
        return
    keep = input(f"Keep tag name '{symbol}' the same? [Y/n]: ").strip().lower()
    if keep in ("", "y", "yes"):
        swap(symbol, new_id, pin=True)
        print(f"Pinned {symbol} -> {new_id}")
    else:
        print("Only the instance ID can be swapped here; tag name is the key. "
              "Aborted.")


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "show"
    if cmd == "show":
        _cmd_show()
    elif cmd == "reconcile":
        _cmd_reconcile()
    elif cmd == "swap":
        _cmd_swap()
    else:
        print(f"Unknown command: {cmd}")
        print("Usage: python instance_registry.py [show|reconcile|swap]")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
