#!/usr/bin/env python3
"""Extract only executable code inputs from the user's Japanese disc."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import zipfile

from disc import cue_track, name_hash, open_disc, u32, volume_files

ROOT = Path(__file__).resolve().parent.parent
GAME_HASH = "3bbc636c1d18dba2827b61dab84ae247218d7073eab7482ce382d15402dd829b"


def executable_info(data):
    if data[:8] != b"PS-X EXE" or len(data) < 2048:
        raise ValueError("not a PS-X executable")
    base, length = u32(data, 0x18), u32(data, 0x1C)
    if len(data) != length + 2048 or length % 2048:
        raise ValueError("inconsistent PS-X load size")
    entry = u32(data, 0x10)
    if not base <= entry < base + length:
        raise ValueError("PS-X entry outside loaded image")
    gps = set()
    for offset in range(2048, len(data) - 4, 4):
        high, low = struct.unpack_from("<II", data, offset)
        if high >> 16 == 0x3C1C and low >> 16 == 0x279C:
            gps.add(
                ((high & 65535) << 16) + struct.unpack_from("<h", data, offset + 4)[0]
            )
    if len(gps) != 1:
        raise ValueError("expected a unique startup GP assignment")
    return {
        "load": hex(base),
        "entry": hex(entry),
        "gp": hex(gps.pop()),
        "header_size": 2048,
    }


def unpack_zip(path):
    with zipfile.ZipFile(path) as archive:
        cues = [n for n in archive.namelist() if n.lower().endswith(".cue")]
        if len(cues) != 1:
            raise ValueError("archive must contain one disc CUE")
        track = cue_track(archive.read(cues[0]).decode("utf-8-sig"))
        name = str(Path(cues[0]).parent / track)
        info = archive.getinfo(name)
        if info.file_size > 900 * 1024 * 1024:
            raise ValueError("excessive CD track size")
        destination = ROOT / ".build/disc/source.bin"
        destination.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(info) as source, destination.open("wb") as output:
            shutil.copyfileobj(source, output)
        return destination


def extract(path, scan=False):
    path = Path(path).expanduser().resolve()
    source = unpack_zip(path) if path.suffix.lower() == ".zip" else path
    files = open_disc(source)
    if "SLPS_030.40" not in files:
        raise ValueError("expected the SLPS-03040 Japanese disc")
    game = files["TENCHU2/GAME.EXE"]
    if hashlib.sha256(game.read(0, game.size)).hexdigest() != GAME_HASH:
        raise ValueError("unsupported GAME.EXE revision")
    volume = volume_files(files["TENCHU2/VOLUME.DAT"])
    images, contents, module_paths = {}, {}, set()
    for name, file in sorted(files.items()):
        if name != "SLPS_030.40" and not name.endswith(".EXE"):
            continue
        if file.size > 2 * 1024 * 1024:
            raise ValueError("excessive executable size")
        data = file.read(0, file.size)
        target = Path(name).name.lower()
        images[target] = {
            "disc_path": name,
            "path": f"discs/jp/{target}",
            **executable_info(data),
        }
        contents[target] = data
        module_paths.update(
            p.decode("ascii")
            for p in re.findall(rb"[a-z]:\\[^\x00\r\n]+?\.bin\x00", data, re.I)
        )
    for path_name in sorted(module_paths):
        path_name = path_name.rstrip("\x00")
        directory, name = path_name.rsplit("\\", 1)
        file = volume[(name_hash(directory), name_hash(name))]
        if file.size > 2 * 1024 * 1024:
            raise ValueError("excessive module size")
        target = f"{directory.split(chr(92))[-2]}/{name}".lower()
        images[target] = {
            "volume_path": path_name,
            "path": f"discs/jp/modules/{target}",
            "header_size": 0,
        }
        contents[target] = file.read(0, file.size)
    for target, data in contents.items():
        images[target].update(size=len(data), sha256=hashlib.sha256(data).hexdigest())
    if not scan:
        expected = json.loads((ROOT / "config/images.json").read_text())
        if set(expected) != set(images):
            raise ValueError("executable/module inventory changed")
        for target, spec in images.items():
            if any(expected[target].get(key) != value for key, value in spec.items()):
                raise ValueError(f"image identity or metadata changed: {target}")
    for target, data in contents.items():
        destination = ROOT / images[target]["path"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        print(f"{target:22} {len(data):7} {images[target]['sha256']}")
    report = ROOT / ".build/extraction.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(
        json.dumps({"source": str(path), "images": images}, indent=2) + "\n"
    )
    return images


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "disc", type=Path, help="ZIP, CUE, BIN, ISO or extracted disc directory"
    )
    parser.add_argument(
        "--scan",
        action="store_true",
        help="bootstrap inventory; still requires the known JP GAME.EXE hash",
    )
    args = parser.parse_args()
    try:
        extract(args.disc, args.scan)
    except (ValueError, KeyError, OSError, struct.error, zipfile.BadZipFile) as error:
        parser.exit(1, f"extract: {error}\n")
