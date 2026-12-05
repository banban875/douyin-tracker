# Douyin Works Tracker

A small personal tool that tracks how my Douyin posts perform over time.

It uses the official `douyin-open-cli` (Douyin Open Platform) to pull the
works list of my own account, saves a dated snapshot of every post's
likes / comments / shares / collects, and prints a report showing the
delta of each post against the previous snapshot — so I can see which
posts are still growing days after publishing, instead of guessing.

## Why

The official CLI returns engagement counts but no history. One snapshot
tells you where a post is; two snapshots tell you whether it is still
alive. This tool is the missing memory.

## Usage

```bash
# prerequisite: douyin-open-cli installed and logged in
douyin-open-cli auth status

python3 tracker.py            # take a snapshot, print the delta report
python3 tracker.py --history  # list all snapshot timestamps
```

Snapshots are appended to `data/snapshots.jsonl` (one JSON object per run).
The CLI login is valid for one day; when it expires the tool stops with a
clear message telling you to re-login by scanning a QR code.

## Notes

- Read-only: the tool never publishes, comments, or modifies anything.
- Works on my own account only — the official API does not expose other
  accounts' data to this endpoint.
- No dependencies beyond Python 3 and the official CLI.

---

抖音作品数据追踪：通过抖音开放平台官方 CLI 拉取自己账号的作品数据，
按天存快照，对比每条作品的点赞/评论/分享/收藏涨跌，方便复盘哪些
作品还在长尾增长。只读，不做任何发布或修改操作。
