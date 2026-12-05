#!/usr/bin/env python3
"""Douyin Works Tracker

Pulls the works list of the logged-in Douyin account through the official
douyin-open-cli, stores a dated snapshot, and reports per-work deltas
(likes / comments / shares / collects) against the previous snapshot.

Usage:
    python3 tracker.py            # take a snapshot and show the report
    python3 tracker.py --history  # show all snapshot times

Requires: douyin-open-cli installed and logged in (`douyin-open-cli auth status`).
Snapshots are appended to data/snapshots.jsonl (one JSON object per line).
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SNAPSHOT_FILE = os.path.join(HERE, "data", "snapshots.jsonl")
CLI = os.path.expanduser("~/.local/bin/douyin-open-cli")


def run_cli(args):
    proc = subprocess.run([CLI] + args, capture_output=True, text=True, timeout=60)
    out = proc.stdout.strip()
    if not out:
        raise RuntimeError(f"CLI returned nothing: {proc.stderr.strip()[:200]}")
    payload = json.loads(out)
    if not payload.get("ok"):
        raise RuntimeError(f"CLI error: {json.dumps(payload.get('error'), ensure_ascii=False)}")
    return payload["data"]


def check_login():
    data = run_cli(["auth", "status"])
    if data.get("credential_status") != "valid":
        raise RuntimeError(
            "Douyin login is not valid. Run `douyin-open-cli auth login --begin`, "
            "scan the QR code with the Douyin app, then `douyin-open-cli auth login --complete`."
        )
    return data


def fetch_works(count=20):
    data = run_cli(["video", "list", "--count", str(count)])
    inner = data.get("data") or {}
    works = []
    for entry in inner.get("AwemeList") or []:
        info = entry.get("ItemInfo") or {}
        base = info.get("BaseInfo") or {}
        stats = info.get("StatisticsInfo") or {}
        desc = (base.get("Desc") or "").replace("\n", " ")
        title = desc.split("#")[0].strip()[:28] or "(no text)"
        works.append(
            {
                "id": base.get("Id"),
                "created": base.get("CreateTime"),
                "title": title,
                "likes": stats.get("DiggCountI64", 0),
                "comments": stats.get("CommentCountI64", 0),
                "shares": stats.get("ShareCountI64", 0),
                "collects": stats.get("CollectCount", 0),
            }
        )
    return works


def load_snapshots():
    if not os.path.exists(SNAPSHOT_FILE):
        return []
    snaps = []
    with open(SNAPSHOT_FILE, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                snaps.append(json.loads(line))
    return snaps


def save_snapshot(works):
    os.makedirs(os.path.dirname(SNAPSHOT_FILE), exist_ok=True)
    snap = {"taken_at": datetime.now().astimezone().isoformat(timespec="seconds"), "works": works}
    with open(SNAPSHOT_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(snap, ensure_ascii=False) + "\n")
    return snap


def fmt_delta(cur, prev):
    if prev is None:
        return "  new " if cur else "     "
    d = cur - prev
    if d == 0:
        return "    ="
    return f"{d:>+5}"


def report(current, previous):
    prev_by_id = {}
    if previous:
        prev_by_id = {w["id"]: w for w in previous["works"]}
    when = previous["taken_at"] if previous else None
    print(f"\n{'work':<30} {'likes':>7} {'cmts':>6} {'shares':>7} {'colls':>6}   deltas vs {when or '—'}")
    print("-" * 96)
    totals = [0, 0, 0, 0]
    for w in sorted(current["works"], key=lambda x: -x["likes"]):
        p = prev_by_id.get(w["id"])
        deltas = " ".join(
            fmt_delta(w[k], p[k] if p else None) for k in ("likes", "comments", "shares", "collects")
        )
        print(f"{w['title']:<30} {w['likes']:>7} {w['comments']:>6} {w['shares']:>7} {w['collects']:>6}   {deltas}")
        for i, k in enumerate(("likes", "comments", "shares", "collects")):
            totals[i] += w[k]
    print("-" * 96)
    print(f"{'TOTAL (' + str(len(current['works'])) + ' works)':<30} {totals[0]:>7} {totals[1]:>6} {totals[2]:>7} {totals[3]:>6}")


def main():
    ap = argparse.ArgumentParser(description="Track Douyin works stats over time")
    ap.add_argument("--history", action="store_true", help="list snapshot times and exit")
    ap.add_argument("--count", type=int, default=20, help="how many works to fetch")
    args = ap.parse_args()

    if args.history:
        snaps = load_snapshots()
        if not snaps:
            print("No snapshots yet.")
        for s in snaps:
            print(f"{s['taken_at']}  ({len(s['works'])} works)")
        return

    check_login()
    works = fetch_works(args.count)
    if not works:
        print("No works returned.")
        sys.exit(1)
    snaps = load_snapshots()
    previous = snaps[-1] if snaps else None
    current = save_snapshot(works)
    print(f"Snapshot saved: {current['taken_at']} -> {SNAPSHOT_FILE}")
    report(current, previous)
    if previous is None:
        print("\nFirst snapshot: this is the baseline. Run again tomorrow to see deltas.")


if __name__ == "__main__":
    main()
