#!/usr/bin/env python3
"""Draw TACO on the GitHub contribution graph with backdated empty commits.

usage: draw.py SUNDAY COMMITS_PER_PIXEL [--from DATE] [--until DATE] [--dry-run]

SUNDAY is the first day of the word's first column (YYYY-MM-DD). The word is
15 columns wide and uses the Monday to Friday rows. Commits are added on top of
the current branch; they only show on the graph once they are on main.

GitHub only counts the newest 1,000 commits of a push, so draw a big word in
batches with --from and --until (inclusive), and get each batch onto main
before starting the next one.
"""
import datetime as dt
import subprocess
import sys

WORD = [
    "###.###.###.###",
    ".#..#.#.#...#.#",
    ".#..###.#...#.#",
    ".#..#.#.#...#.#",
    ".#..#.#.###.###",
]
AUTHOR = "Freddy <jzedazi@gmail.com>"
TRAILER = """

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01L4Avpix9XmkZEP7BmgaCVQ
"""


def git(*args, **kw):
    return subprocess.run(["git", *args], check=True, stdout=subprocess.PIPE, **kw).stdout


def option(name, default):
    return dt.date.fromisoformat(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def main():
    start = dt.date.fromisoformat(sys.argv[1])
    per_day = int(sys.argv[2])
    if start.weekday() != 6:
        sys.exit("SUNDAY must be a Sunday")
    days = sorted(
        start + dt.timedelta(days=7 * col + row + 1)
        for row, line in enumerate(WORD)
        for col, c in enumerate(line)
        if c == "#"
    )
    first, last = option("--from", days[0]), option("--until", days[-1])
    days = [d for d in days if first <= d <= last]
    if not days:
        sys.exit("no pixels between those dates")
    if len(days) * per_day > 990:
        sys.exit("over 990 commits: GitHub would not count them all, use --from and --until")
    print("\n".join(WORD))
    print(f"{len(days)} days, {days[0]} to {days[-1]}, {len(days) * per_day} commits")
    if "--dry-run" in sys.argv:
        return
    branch = git("symbolic-ref", "HEAD").decode().strip()
    tip = git("rev-parse", "HEAD").decode().strip()
    out = []
    for day in days:
        for i in range(per_day):
            when = dt.datetime.combine(day, dt.time(12), dt.timezone(dt.timedelta(hours=-3)))
            stamp = f"{int(when.timestamp()) + 60 * (i + 1)} -0300"
            msg = f"taco 🐕 {day} #{i + 1}{TRAILER}".encode()
            head = f"commit {branch}\nauthor {AUTHOR} {stamp}\ncommitter {AUTHOR} {stamp}\ndata {len(msg)}\n"
            parent = f"from {tip}\n" if not out else ""
            out.append(head.encode() + msg + b"\n" + parent.encode() + b"\n")
    git("fast-import", "--quiet", input=b"".join(out))


if __name__ == "__main__":
    main()
