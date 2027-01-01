#!/usr/bin/env python3
import json, re, subprocess, time, urllib.request

EL_RPC = "http://127.0.0.1:8545"
CL_API = "http://127.0.0.1:3500"
SVC_FILE = "/etc/systemd/system/lltc-beacon.service"

def http_json(url, payload=None):
    data = json.dumps(payload).encode() if payload else None
    headers = {"Content-Type": "application/json"} if payload else {}
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=5) as r:
        return json.loads(r.read())

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)

def beacon_uptime_sec():
    out = run(["systemctl", "show", "lltc-beacon", "-p", "ActiveEnterTimestampMonotonic", "--value"]).stdout.strip()
    if not out or out == "0":
        return 0
    up = float(open("/proc/uptime").read().split()[0])
    return max(0, up - (int(out) / 1e6))

def set_sync_from(val):
    txt = open(SVC_FILE).read()
    new_txt = re.sub(r"--sync-from=\S+", f"--sync-from={val}", txt)
    if new_txt != txt:
        open(SVC_FILE, "w").write(new_txt)
        run(["systemctl", "daemon-reload"])

def main():
    if run(["systemctl", "is-active", "--quiet", "lltc-geth"]).returncode != 0:
        return
    if run(["systemctl", "is-active", "--quiet", "lltc-beacon"]).returncode != 0:
        return

    try:
        head = http_json(f"{CL_API}/eth/v1/beacon/headers/head")
    except Exception as e:
        print(f"[watchdog] CL unreachable: {e}")
        return

    slot = head["data"]["header"]["message"]["slot"]
    if not head.get("execution_optimistic", False):
        set_sync_from("head")
        print(f"[watchdog] OK | CL Slot: {slot} | optimistic: False")
        return

    uptime = beacon_uptime_sec()
    if uptime < 60:
        print(f"[watchdog] optimistic=True but uptime={int(uptime)}s (<60s), waiting...")
        return

    el = http_json(EL_RPC, {"jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["latest", False], "id": 1})["result"]
    el_hash = el["hash"].lower()
    fc = http_json(f"{CL_API}/eth/v1/debug/fork_choice")
    match = next(((n["slot"], n["block_root"]) for n in reversed(fc.get("fork_choice_nodes", [])) if n.get("execution_block_hash", "").lower() == el_hash), None)
    if not match:
        print(f"[watchdog] No matching fork_choice node for EL {el_hash[:14]}")
        return

    print(f"[watchdog] Realigning beacon to Slot {match[0]} ({match[1][:14]})...")
    set_sync_from(match[1])
    run(["systemctl", "restart", "lltc-beacon"])
    if run(["systemctl", "is-active", "--quiet", "lltc-validator"]).returncode == 0:
        run(["systemctl", "restart", "lltc-validator"])

    time.sleep(30)
    set_sync_from("head")

if __name__ == "__main__":
    main()
