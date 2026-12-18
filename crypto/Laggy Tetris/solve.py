"""Full solve: crack RNG from leaked scores, plan with full lookahead, play live."""
import json
import sys
import time

import requests

import engine
import planner
from crack import crack

BASE = "http://34.100.195.217:8081"


def main():
    r = requests.post(f"{BASE}/api/start", json={}, timeout=10)
    r.raise_for_status()
    data = r.json()
    t0 = time.time()
    print("start response:", json.dumps(data))
    token = data["token"]
    deal = data["deal"]
    scores = data["scores"]

    sol = crack(scores)
    if sol is None:
        print("CRACK FAILED")
        sys.exit(1)
    rng = engine.Rng(*sol)
    g, got_deal, got_scores = engine.Game.new(rng)
    got_deal = got_deal.decode()
    print("cracked state:", sol)
    print("deal match:", got_deal == deal, got_deal, deal)
    print("scores match:", got_scores == scores)
    if got_deal != deal or got_scores != scores:
        print("CRACK VERIFICATION FAILED, aborting")
        sys.exit(1)

    t_plan0 = time.time()
    windows = planner.plan_game(g, max_windows=engine.MAX_WINDOWS)
    t_plan1 = time.time()
    print(f"planned {len(windows)} windows in {t_plan1-t_plan0:.2f}s; "
          f"local status={g.status} lines={g.lines} locked={g.locked}")
    for i, w in enumerate(windows):
        print(f"  window {i+1} ({len(w)} actions): {w}")

    last = None
    for i in range(1, len(windows) + 1):
        need_ms = i * engine.WINDOW_MS
        while True:
            elapsed_ms = (time.time() - t0) * 1000
            if elapsed_ms + 500 >= need_ms:
                break
            time.sleep((need_ms - 500 - elapsed_ms) / 1000.0 + 0.05)
        payload = {"token": token, "windows": windows[:i]}
        resp = requests.post(f"{BASE}/api/play", json=payload, timeout=10)
        try:
            j = resp.json()
        except Exception:
            print("non-json response", resp.status_code, resp.text)
            break
        last = j
        if resp.status_code != 200:
            print(f"window {i}: HTTP {resp.status_code} -> {j}")
            if j.get("code") == "too_early":
                time.sleep(0.3)
                # retry this window index
                continue
            break
        print(f"window {i}: status={j.get('status')} lines={j.get('lines')} windows={j.get('windows')}")
        if j.get("status") == "won":
            print("WON. flag:", j.get("flag"))
            with open("flag.txt", "w") as f:
                f.write(j["flag"].strip() + "\n")
            return
        if j.get("status") == "lost":
            print("LOST:", j.get("reason"))
            print("board:")
            for row in j.get("board", []):
                print(row)
            return
    print("finished loop without a terminal status; last response:", json.dumps(last))


if __name__ == "__main__":
    main()
