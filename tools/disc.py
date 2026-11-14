"""Read bounded ISO9660 files and the T2 hashed volume without extracting assets."""

from dataclasses import dataclass
from pathlib import Path
import re
import struct


def u32(data, offset=0):
    return struct.unpack_from("<I", data, offset)[0]


def checked_span(offset, size, length):
    if offset < 0 or size < 0 or offset + size > length:
        raise ValueError(f"span {offset:#x}+{size:#x} exceeds {length:#x}")


@dataclass
class File:
    path: Path

    @property
    def size(self):
        return self.path.stat().st_size

    def read(self, offset, size):
        checked_span(offset, size, self.size)
        with self.path.open("rb") as stream:
            stream.seek(offset)
            data = stream.read(size)
        if len(data) != size:
            raise ValueError("short file read")
        return data


@dataclass
class Span:
    parent: object
    offset: int
    size: int

    def __post_init__(self):
        checked_span(self.offset, self.size, self.parent.size)

    def read(self, offset, size):
        checked_span(offset, size, self.size)
        return self.parent.read(self.offset + offset, size)


class Sectors:
    def __init__(self, path, stride, payload):
        self.file = File(Path(path))
        self.stride, self.payload = stride, payload
        if self.file.size % stride:
            raise ValueError("disc has a truncated sector")
        self.size = self.file.size // stride * 2048

    def read(self, offset, size):
        checked_span(offset, size, self.size)
        result = bytearray()
        with self.file.path.open("rb") as stream:
            while size:
                sector, within = divmod(offset, 2048)
                count = min(size, 2048 - within)
                stream.seek(sector * self.stride + self.payload + within)
                part = stream.read(count)
                if len(part) != count:
                    raise ValueError("short disc read")
                result.extend(part)
                size -= count
                offset += count
        return bytes(result)


def cue_track(text):
    files = re.findall(r'^\s*FILE\s+"([^"]+)"\s+BINARY\s*$', text, re.M | re.I)
    tracks = re.findall(r"^\s*TRACK\s+(\d+)\s+(\S+)\s*$", text, re.M | re.I)
    indices = re.findall(r"^\s*INDEX\s+01\s+(\S+)\s*$", text, re.M | re.I)
    if len(files) != 1 or tracks != [("01", "MODE2/2352")] or indices != ["00:00:00"]:
        raise ValueError("expected one MODE2/2352 track with INDEX 01 at 00:00:00")
    if re.search(r"^\s*(PREGAP|POSTGAP|INDEX\s+00)\b", text, re.M | re.I):
        raise ValueError("pregapped disc layouts are not supported")
    return files[0]


def iso_files(source):
    descriptor = source.read(16 * 2048, 2048)
    if descriptor[:7] != b"\x01CD001\x01":
        raise ValueError("missing ISO9660 primary volume descriptor")
    if struct.unpack_from("<H", descriptor, 128)[0] != 2048:
        raise ValueError("expected 2048-byte ISO logical blocks")
    files, seen = {}, set()

    def visit(record, prefix):
        if len(record) < 34:
            raise ValueError("truncated ISO file record")
        sector, size = u32(record, 2), u32(record, 10)
        if record[1] or record[26] or record[27] or record[25] & 0x80:
            raise ValueError("unsupported ISO file record")
        if (
            u32(record, 2) != struct.unpack_from(">I", record, 6)[0]
            or size != struct.unpack_from(">I", record, 14)[0]
        ):
            raise ValueError("inconsistent ISO extent byte orders")
        span = Span(source, sector * 2048, size)
        if record[25] & 2:
            if sector in seen or len(seen) > 1024 or size > 4 * 1024 * 1024:
                raise ValueError("cyclic or excessive ISO directory")
            seen.add(sector)
            data = span.read(0, size)
            offset = 0
            while offset < size:
                length = data[offset]
                if not length:
                    offset = (offset // 2048 + 1) * 2048
                    continue
                checked_span(offset, length, size)
                if length < 34 or offset % 2048 + length > 2048:
                    raise ValueError("invalid ISO directory record")
                child = data[offset : offset + length]
                checked_span(33, child[32], len(child))
                name = child[33 : 33 + child[32]]
                if name not in (b"\0", b"\1"):
                    name = name.decode("ascii").split(";")[0].upper()
                    if name in ("", ".", "..") or "/" in name or "\\" in name:
                        raise ValueError("invalid ISO filename")
                    visit(child, prefix + name + ("/" if child[25] & 2 else ""))
                offset += length
        else:
            if prefix in files:
                raise ValueError("duplicate ISO filename")
            files[prefix] = span

    visit(descriptor[156 : 156 + descriptor[156]], "")
    return files


def open_disc(path):
    path = Path(path)
    if path.is_dir():
        return {
            str(file.relative_to(path)).upper(): File(file)
            for file in path.rglob("*")
            if file.is_file()
        }
    if path.suffix.lower() == ".cue":
        track = cue_track(path.read_text())
        path = path.parent / track
    if File(path).read(16 * 2048, 7) == b"\x01CD001\x01":
        return iso_files(Sectors(path, 2048, 0))
    header = File(path).read(0, 16)
    if header[:12] != b"\x00" + b"\xff" * 10 + b"\x00" or header[15] not in (1, 2):
        raise ValueError("not a supported ISO or raw CD data track")
    return iso_files(Sectors(path, 2352, 24 if header[15] == 2 else 16))


def name_hash(name):
    result = 0
    for index, char in enumerate(name.upper().encode("ascii")):
        for bit in range(8):
            result = (
                result + ((char >> bit) & 1) * (1 << (bit * 4 + index % 4))
            ) & 0xFFFFFFFF
    return result


def volume_files(volume):
    header = volume.read(0, 16)
    count, directories = u32(header, 8), u32(header, 12)
    if u32(header) != 0xA0A28433 or count > 16384 or directories > 1024:
        raise ValueError("not the supported Japanese T2 volume")
    table = volume.read((16 + directories * 8 + 2047) // 2048 * 2048, count * 16)
    result = {}
    for sector, size, directory, name in struct.iter_unpack("<IIII", table):
        key = directory, name
        if key in result:
            raise ValueError("duplicate volume identity")
        result[key] = Span(volume, sector * 2048, size)
    return result
