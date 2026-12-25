#!/usr/bin/env python3
"""Check the dataset for problems that break clones or benchmarks.

Usage: python scripts/check_dataset.py   (Python 3.8+, needs only git)

Reads the staged/committed file list from git, so it also works on systems
where a broken file name cannot be checked out. Checks:
  * file names that are illegal, too long, or collide on Windows/macOS
  * byte-identical images appearing more than once (train/test leakage,
    or one image under two labels)
Resized, cropped or re-watermarked copies are NOT detected.
"""
import collections
import os
import re
import subprocess
import sys

MAX_NAME = 100
ILLEGAL = re.compile(r'[<>:"\\|?*\x00-\x1f]')
RESERVED = re.compile(r"(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?", re.I)


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    raw = subprocess.run(["git", "-C", root, "ls-files", "-s", "-z"],
                         stdout=subprocess.PIPE, check=True).stdout
    problems = []
    by_blob = collections.defaultdict(list)
    by_lower = collections.defaultdict(list)
    for entry in filter(None, raw.split(b"\0")):
        meta, path = entry.split(b"\t", 1)
        path = path.decode("utf-8")
        by_lower[path.lower()].append(path)
        if path.startswith(("train/", "test/")):
            by_blob[meta.split()[1]].append(path)
        for part in path.split("/"):
            if ILLEGAL.search(part) or RESERVED.fullmatch(part) or part[-1] in ". ":
                problems.append("illegal on Windows: " + path)
            if len(part) > MAX_NAME:
                problems.append("name over %d characters: %s" % (MAX_NAME, path))
    for paths in by_lower.values():
        if len(paths) > 1:
            problems.append("differ only by case: " + " | ".join(paths))
    for paths in by_blob.values():
        if len(paths) > 1:
            problems.append("identical images: " + " | ".join(paths))
    print("\n".join(problems))
    print("%d images, %d problem(s)" % (sum(map(len, by_blob.values())), len(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
