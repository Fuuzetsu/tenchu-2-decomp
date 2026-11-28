#!/usr/bin/env python3
"""Reject private inputs and binary/generated files in the Git index or history.

The public project is text source and metadata. Inspect Git objects, not ignored
working files: --history also catches a forbidden file deleted by a later commit.
This is a content/path guard, not a substitute for a dedicated secret scanner.
"""

import argparse
from pathlib import Path, PurePosixPath
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
PRIVATE_DIRS = {
    ".build",
    ".direnv",
    ".ruff_cache",
    "__pycache__",
    "assets",
    "bios",
    "build",
    "captures",
    "discs",
    "disks",
    "original",
    "private",
    "scratch",
}
PRIVATE_SUFFIXES = {
    ".7z",
    ".bin",
    ".chd",
    ".cue",
    ".dat",
    ".dll",
    ".elf",
    ".exe",
    ".gz",
    ".img",
    ".iso",
    ".mcr",
    ".o",
    ".obj",
    ".pbp",
    ".png",
    ".psf",
    ".pyc",
    ".rar",
    ".rom",
    ".sav",
    ".state",
    ".str",
    ".tar",
    ".tim",
    ".vag",
    ".vb",
    ".vh",
    ".wav",
    ".zip",
}


def forbidden_path(name):
    path = PurePosixPath(name.lower())
    return (
        any(part in PRIVATE_DIRS for part in path.parts[:-1])
        or path.suffix in PRIVATE_SUFFIXES
        or path.name in {".env", "id_rsa", "id_ed25519", "slps_030.40"}
        or path.name.startswith(".env.")
    )


def text_blob(data):
    if b"\0" in data:
        return False
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


def git(*args, root=ROOT):
    return subprocess.check_output(["git", *args], cwd=root)


def audit(root=ROOT, history=False):
    objects = {}
    errors = []
    for entry in git("ls-files", "--stage", "-z", root=root).split(b"\0"):
        if not entry:
            continue
        metadata, raw_path = entry.split(b"\t", 1)
        mode, oid, stage = metadata.decode().split()
        path = raw_path.decode("utf-8")
        if mode not in {"100644", "100755"} or stage != "0":
            errors.append(f"{path}: non-regular file or unresolved index entry")
        if forbidden_path(path):
            errors.append(f"{path}: private/generated path in index")
        objects[oid] = path
    if history:
        # rev-list emits a blob once, even when it appeared under multiple names.
        # Inspect changed paths too, so a renamed/reused text blob cannot hide a
        # forbidden historical path behind its harmless current name.
        paths = git(
            "log",
            "--all",
            "--format=",
            "--name-only",
            "--diff-filter=ACMR",
            "-z",
            root=root,
        )
        for raw_path in paths.split(b"\0"):
            path = raw_path.decode("utf-8").strip("\n")
            if path and forbidden_path(path):
                errors.append(f"{path}: private/generated file in history")
        for entry in (
            git("rev-list", "--objects", "--all", root=root).decode().splitlines()
        ):
            oid, _, path = entry.partition(" ")
            objects.setdefault(oid, path)
    checked = 0
    # Feed one object at a time so neither pipe can fill and deadlock the scan.
    with subprocess.Popen(
        ["git", "cat-file", "--batch"],
        cwd=root,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as process:
        for oid, path in objects.items():
            process.stdin.write((oid + "\n").encode())
            process.stdin.flush()
            _, kind, size = process.stdout.readline().split()
            data = process.stdout.read(int(size))
            if process.stdout.read(1) != b"\n":
                raise ValueError("malformed git cat-file response")
            if kind == b"blob":
                checked += 1
                if forbidden_path(path):
                    errors.append(f"{path}: private/generated blob ({oid[:12]})")
                if not text_blob(data):
                    errors.append(f"{path}: binary/non-UTF-8 blob ({oid[:12]})")
        process.stdin.close()
        if process.wait() != 0:
            raise ValueError("git cat-file failed")
    return checked, sorted(set(errors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--history", action="store_true", help="scan all reachable Git history too"
    )
    args = parser.parse_args()
    count, errors = audit(history=args.history)
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return 1
    print(
        f"Publication guard: {count} text blobs checked; no private/binary paths or contents"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
