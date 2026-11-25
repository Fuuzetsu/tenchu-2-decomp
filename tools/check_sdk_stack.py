#!/usr/bin/env python3
"""Check complete matrix stack, transform and transpose source with real callers.

Retail, rebuilt and relocated source execute CPU/COP2 instructions. The bounded
matrix model supplies numerical MAC/IR values, not computed FLAG or timing. The
FLAG transfer, including a null output pointer, is checked with a seeded value.
These authored checks do not establish rendered pixels or ordinary play.
"""

from collections import Counter
import itertools
import json
import struct
import subprocess

import unicorn
from unicorn import mips_const as mips

from build import PREFIX, compile_assembly, compile_c, run
from check_geometry import RETURN, ROOT, SOURCE_ARENA, Machine, memory_address, short
from check_graphics import get, put
from check_sdk_coordinates import matrix
from check_sdk_trig import bindings
from check_trial_camera import verified_images
from check_trial_engine import SAVED, same
from gte_matrix import BODIES, matrix_cop2

CODE, SAVED_RETURN, TABLE = (SOURCE_ARENA + n for n in (0x50000, 0x70000, 0x80000))
STATE, WORK = SAVED_RETURN + 12, 0x80180000
# Stop before the adjacent retail trig table, which begins at state + 772.
REGION_BYTES = 896
ENTRIES = (
    "PushMatrix",
    "PopMatrix",
    "RotTrans",
    "SetRotMatrix",
    "SetTransMatrix",
    "RotMatrixYXZ",
    "TransposeMatrix",
)
ERRORS = (
    b"Error: Can't push matrix,stack(max 20) is full!\n",
    b"Error: Can't pop matrix,stack is empty!\n",
)
STACK_DATA = "src/sdk/gte_matrix_stack_data.c"
RETURN_DATA = "src/sdk/gte_matrix_return.c"
TRIG_DATA = "src/sdk/gte_rotation_table.c"


def source_pack(target, original, relocate_data=True):
    """Link complete bodies and C storage, optionally retaining consumer bindings."""
    symbols = bindings(target)
    spec = json.loads((ROOT / "config/images.json").read_text())[target]
    units = json.loads((ROOT / "config/units.json").read_text())[target]
    selected = [
        u
        for u in units
        if set(ENTRIES).intersection(u.get("functions", ()))
        or u["source"] in (STACK_DATA, RETURN_DATA, TRIG_DATA)
    ]
    selected.append({"source": "nonmatching/sdk/gte_transpose.c"})
    work = ROOT / ".build/fixtures" / target / f"stack-{int(relocate_data)}"
    objects = {}
    for index, unit in enumerate(selected):
        source = ROOT / unit["source"]
        objects[unit["source"]] = (
            compile_assembly(source, work / str(index))
            if unit.get("kind") == "asm"
            else compile_c(source, work / str(index))
        )
    locations = {
        ".text": CODE,
        ".save": SAVED_RETURN if relocate_data else symbols["SdkMatrixSavedReturn"],
        ".stack": STATE if relocate_data else symbols["SdkMatrixStackState"],
        ".trig": TABLE if relocate_data else symbols["SdkRotationTrig"],
    }
    script, elf = work / "pack.ld", work / "pack.elf"
    script.write_text(
        f'_gp = {spec["gp"]};\nINCLUDE "config/{target}.symbols.ld"\n'
        + "\n".join(f'INPUT("{obj}")' for obj in objects.values())
        + f"\nSECTIONS {{ .text {CODE:#x} : SUBALIGN(4) {{ *(.text) }}\n"
        + f".save {locations['.save']:#x} : {{ *(.sdata) }}\n"
        + f'.stack {locations[".stack"]:#x} : SUBALIGN(4) {{ "{objects[STACK_DATA]}"(.data) }}\n'
        + f".trig {locations['.trig']:#x} : SUBALIGN(4) {{ *(.data) }}\n"
        + ".unexpected : { *(.rodata .bss .sbss COMMON) }\n"
        + ".rel.dyn : { *(.rel.dyn) }\n"
        + "/DISCARD/ : { *(.reginfo .MIPS.abiflags .pdr .mdebug* .comment .note* .gnu.attributes) } }\n"
        + 'ASSERT(SIZEOF(.save) == 4 && SIZEOF(.stack) == 734 && SIZEOF(.trig) == 16384, "wrong matrix data extent")\n'
        + 'ASSERT(SIZEOF(.text) < 0x10000, "matrix code exceeds reservation")\n'
        + 'ASSERT(SIZEOF(.unexpected) == 0 && SIZEOF(.rel.dyn) == 0, "unowned matrix section")\n'
    )
    run([PREFIX + "ld", "-EL", "--orphan-handling=error", "-T", script, "-o", elf])
    names = {
        name: int(at, 16) & 0xFFFFFFFF
        for at, _, name in (
            line.split()
            for line in subprocess.check_output(
                [PREFIX + "nm", "--defined-only", elf], text=True
            ).splitlines()
        )
    }
    chunks = []
    base = int(spec["load"], 0) - spec["header_size"]
    for section, address in locations.items():
        binary = work / (section[1:] + ".bin")
        run([PREFIX + "objcopy", "-O", "binary", "-j", section, elf, binary])
        data = binary.read_bytes()
        entries = []
        if section == ".text":
            entries = [(symbols[n], names[n] - address) for n in ENTRIES]
            if any(not 0 <= offset < len(data) for _, offset in entries):
                raise ValueError("incomplete matrix stack source pack")
        else:
            symbol = {
                ".save": "SdkMatrixSavedReturn",
                ".stack": "SdkMatrixStackState",
                ".trig": "SdkRotationTrig",
            }[section]
            offset = symbols[symbol] - base
            if data != original[offset : offset + len(data)]:
                raise ValueError(f"relocated matrix data differs: {symbol}")
        chunks.append((address, data, entries))
    return chunks, {name: names[name] for name in ENTRIES}


class StackMachine(Machine):
    def __init__(self, image, symbols, gp, source=None):
        super().__init__(image, gp=gp, sqrt_address=symbols["SquareRoot0"])
        self.symbols, self.source = symbols, bool(source)
        self.state = STATE if source else symbols["SdkMatrixStackState"]
        self.saved = self.state - 12
        self.routes = source[1] if source else {n: symbols[n] for n in ENTRIES}
        self.entries = Counter()
        self.events, self.diagnostics, self.action = [], [], None
        self.poison = []
        if source:
            for at, data, _ in source[0]:
                self.load_source(at, data)
            for at, size in (
                (symbols["SdkMatrixStackState"] - 128, REGION_BYTES),
                (symbols["SdkRotationTrig"], 16384),
            ):
                data = b"\xd3" * size
                put(self, at, data)
                self.poison.append((at, data))
        for name in ENTRIES:
            at = self.routes[name]
            size = BODIES.get(symbols[name], 652 if name == "RotMatrixYXZ" else 64)
            if source and name == "TransposeMatrix":
                size = 68
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.enter, name, begin=at, end=at)
            self.cpu.hook_add(
                unicorn.UC_HOOK_CODE, self.instruction, begin=at, end=at + size - 4
            )
        at = symbols["printf"]
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.diagnostic, begin=at, end=at)
        self.cpu.hook_add(unicorn.UC_HOOK_MEM_READ, self.read_memory)
        # A changed shared RA must actually be followed, then return normally.
        put(
            self,
            RETURN + 16,
            struct.pack("<2I", 0x08000000 | (RETURN >> 2 & 0x3FFFFFF), 0),
        )
        self.cpu.hook_add(
            unicorn.UC_HOOK_CODE,
            self.return_trampoline,
            begin=RETURN + 16,
            end=RETURN + 16,
        )

    def return_trampoline(self, cpu, address, size, data):
        self.trampoline_visits += 1

    def enter(self, cpu, address, size, name):
        self.entries[name] += 1

    def instruction(self, cpu, address, size, data):
        instruction = struct.unpack("<I", get(self, address, 4))[0]
        op = instruction >> 26
        rs, rt = (instruction >> 21) & 31, (instruction >> 16) & 31
        if op in (0x28, 0x29, 0x2B, 0x3A):
            at = memory_address(
                cpu.reg_read(mips.UC_MIPS_REG_0 + rs) + short(instruction)
            )
            width = {0x28: 1, 0x29: 2, 0x2B: 4, 0x3A: 4}[op]
            value = (
                self.gte_data[rt]
                if op == 0x3A
                else cpu.reg_read(mips.UC_MIPS_REG_0 + rt)
            )
            # Observe before execution: memory-write hooks on JR delay slots can
            # leave Unicorn's pending branch stale for the next invocation.
            self.events.append((at, width, value & ((1 << (8 * width)) - 1)))
            if self.action:
                self.action(self, "store", at)
        if op == 0x12 and rs == 6 and self.action:
            self.action(self, "publish", (instruction >> 11) & 31)
        matrix_cop2(self, cpu, address, size, None)

    def diagnostic(self, cpu, address, size, data):
        at = cpu.reg_read(mips.UC_MIPS_REG_A0)
        self.diagnostics.append(get(self, at, 64).split(b"\0", 1)[0])
        if self.action:
            self.action(self, "printf", at)
        cpu.reg_write(mips.UC_MIPS_REG_V0, 73)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))

    def read_memory(self, cpu, access, address, size, value, data):
        at = memory_address(address)
        for original, poison in self.poison:
            low = memory_address(original)
            if max(at, low) < min(at + size, low + len(poison)):
                raise ValueError("relocated matrix source read original storage")

    def reset(self, depth=0, pattern=0):
        state = bytearray(
            (i * 31 + 57 + pattern * 19) & 255 for i in range(REGION_BYTES)
        )
        struct.pack_into("<I", state, 128, depth & 0xFFFFFFFF)
        state[128 + 644 : 128 + 734] = ERRORS[0].ljust(49, b"\0") + ERRORS[1].ljust(
            41, b"\0"
        )
        put(self, self.state - 128, bytes(state))
        put(self, WORK, bytes((i * 29 + pattern * 17) & 255 for i in range(512)))
        put(self, 0, b"\xa5" * 16)
        self.gte_control[:] = [
            (0x12345678 + i * 0x31313131 + pattern) & 0xFFFFFFFF for i in range(32)
        ]
        self.gte_control[4] = short(self.gte_control[4])
        self.gte_data[:] = [0x56780000 + i for i in range(32)]
        self.events, self.diagnostics, self.action = [], [], None
        self.trampoline_visits = 0
        return state

    def call(self, name, *args):
        saved = [0x12340000 + i * 17 for i in range(len(SAVED))]
        for register, value in zip(SAVED, saved):
            self.cpu.reg_write(register, value)
        result = super().call(self.routes[name], *args)
        if (
            self.cpu.reg_read(mips.UC_MIPS_REG_SP) != 0x801FF000
            or self.cpu.reg_read(mips.UC_MIPS_REG_GP) != self.gp
            or [self.cpu.reg_read(r) for r in SAVED] != saved
        ):
            raise ValueError("matrix stack returning ABI differs")
        for at, poison in self.poison:
            if get(self, at, len(poison)) != poison:
                raise ValueError("relocated matrix source changed original storage")
        return result

    def snapshot(self):
        return (
            get(self, self.state - 128, REGION_BYTES),
            get(self, WORK, 512),
            get(self, 0, 16),
            tuple(self.gte_control),
            tuple(self.gte_data),
            self.diagnostics[:],
        )


def word(data, offset, value):
    struct.pack_into("<I", data, offset, value & 0xFFFFFFFF)


def stack_expected(state, controls, name, depth):
    error = depth >= 640 if name == "PushMatrix" else depth <= 0
    if error:
        word(state, 116, RETURN)
        return [ERRORS[name == "PopMatrix"]]
    slot = 128 + 4 + (depth if name == "PushMatrix" else depth - 32)
    # Large signed offsets can change only the KSEG bit. Preserve that alias.
    slot = (slot + 128) % 0x80000000 - 128
    if name == "PushMatrix":
        for index in range(8):
            word(state, slot + index * 4, controls[index])
        word(state, 128, depth + 32)
    else:
        word(state, 128, depth - 32)
        controls[:8] = struct.unpack_from("<8I", state, slot)
        controls[4] = short(controls[4])
    return []


def stack_cases(machines):
    count = 0
    depths = (
        *range(0, 673, 32),
        -64,
        -32,
        -28,
        -4,
        4,
        28,
        636,
        736,
        -0x80000000,
        -0x80000000 + 636,
        0x7FFFFFFC,
    )
    for name, depth, pattern in itertools.product(ENTRIES[:2], depths, range(3)):
        for machine in machines:
            expected = machine.reset(depth, pattern)
            controls = machine.gte_control[:]
            diagnostics = stack_expected(expected, controls, name, depth)
            machine.call(name, 1)
            if (
                get(machine, machine.state - 128, REGION_BYTES) != expected
                or machine.gte_control != controls
                or machine.diagnostics != diagnostics
            ):
                raise ValueError(
                    f"matrix stack state/order differs: {name, depth, pattern}"
                )
        same([m.snapshot() for m in machines], (name, depth, pattern))
        count += 1
    for name, depth in itertools.product(ENTRIES[:2], (1, 2, 3, 33, 635)):
        for machine in machines:
            expected = machine.reset(depth)
            controls = machine.gte_control[:]
            if name == "PopMatrix":
                word(expected, 128, depth - 32)
            try:
                machine.call(name)
            except unicorn.UcError as exc:
                if exc.errno not in (
                    unicorn.UC_ERR_READ_UNALIGNED,
                    unicorn.UC_ERR_WRITE_UNALIGNED,
                    unicorn.UC_ERR_EXCEPTION,
                ):
                    raise
            else:
                raise ValueError("unaligned matrix stack did not fault")
            if (
                get(machine, machine.state - 128, REGION_BYTES) != expected
                or machine.gte_control != controls
            ):
                raise ValueError("unaligned stack fault publication differs")
        count += 1
    return count


def live_cases(machines):
    for machine in machines:
        expected = machine.reset(0)
        controls = machine.gte_control[:]
        word(expected, 132, controls[0])
        word(expected, 136, controls[1])
        controls[1], controls[2] = 123, 456
        for i in range(2, 8):
            word(expected, 132 + 4 * i, controls[i])
        word(expected, 128, 32)

        def change_controls(current, event, at):
            if event == "store" and at == memory_address(current.state + 4):
                current.gte_control[1:3] = [123, 456]
                current.action = None

        machine.action = change_controls
        machine.call("PushMatrix")
        if (
            get(machine, machine.state - 128, REGION_BYTES) != expected
            or machine.gte_control != controls
        ):
            raise ValueError("push captured all controls before the first store")
        machine.reset(32)
        expected = bytearray(get(machine, machine.state - 128, REGION_BYTES))
        controls = machine.gte_control[:]
        stack_expected(expected, controls, "PopMatrix", 32)
        word(expected, 136, 123)
        word(expected, 140, 456)
        controls[2] = 456

        def change_slot(current, event, at):
            if event == "publish":
                put(current, current.state + 8, struct.pack("<2I", 123, 456))
                current.action = None

        machine.action = change_slot
        machine.call("PopMatrix")
        if (
            get(machine, machine.state - 128, REGION_BYTES) != expected
            or machine.gte_control != controls
        ):
            raise ValueError("pop captured all slot words before first publication")
        for name, depth in (("PushMatrix", 640), ("PopMatrix", 0)):
            expected = machine.reset(depth)
            controls = machine.gte_control[:]
            word(expected, 116, RETURN + 16)
            word(expected, 128, 32)

            def diagnostic_change(current, event, at):
                if event == "printf":
                    put(current, current.saved, struct.pack("<I", RETURN + 16))
                    put(current, current.state, struct.pack("<I", 32))
                    current.action = None

            machine.action = diagnostic_change
            machine.call(name)
            if (
                get(machine, machine.state - 128, REGION_BYTES) != expected
                or machine.gte_control != controls
                or machine.diagnostics != [ERRORS[name == "PopMatrix"]]
                or machine.trampoline_visits != 1
            ):
                raise ValueError(
                    "diagnostic retried operation or did not reload shared RA"
                )
    return 4


def transform_cases(machines):
    count = 0
    for pattern, delta, flag in itertools.product(
        range(5), (-8, -4, 0, 4, 8, 32), (0, 96, 128, 132, 136, 140, 192)
    ):
        for machine in machines:
            machine.reset(pattern=pattern)
            put(machine, WORK + 256, matrix(pattern))
            machine.call("SetRotMatrix", WORK + 256)
            machine.call("SetTransMatrix", WORK + 256)
            expected = bytearray(get(machine, WORK, 512))
            values = struct.unpack_from("<3h", expected, 128)
            rotation = struct.unpack_from("<9h", expected, 256)
            translation = struct.unpack_from("<3i", expected, 276)
            output = 128 + delta
            stores = []
            for row in range(3):
                total = (translation[row] << 12) + sum(
                    rotation[row * 3 + i] * values[i] for i in range(3)
                )
                total = ((total + (1 << 43)) % (1 << 44)) - (1 << 43)
                word(expected, output + row * 4, total >> 12)
                stores.append(
                    (
                        memory_address(WORK + output + row * 4),
                        4,
                        (total >> 12) & 0xFFFFFFFF,
                    )
                )
            flags = machine.gte_control[31]
            low = bytearray(b"\xa5" * 16)
            word(expected if flag else low, flag, flags)
            stores.append((memory_address(WORK + flag) if flag else 0, 4, flags))
            machine.call(
                "RotTrans", WORK + 128, WORK + output, WORK + flag if flag else 0
            )
            if get(machine, WORK, 512) != expected or get(machine, 0, 16) != low:
                raise ValueError(
                    f"RotTrans input/output/flag alias differs: {pattern, delta, flag}"
                )
            if machine.events[-4:] != stores:
                raise ValueError("RotTrans output/flag order differs")
        same([m.snapshot() for m in machines], (pattern, delta, flag))
        count += 1
    for machine in machines:
        machine.reset()

        def change_flag(current, event, at):
            if event == "store":
                current.gte_control[31] = 0xA1234567
                current.action = None

        machine.action = change_flag
        machine.call("RotTrans", WORK + 128, WORK + 192, 0)
        if get(machine, 0, 4) != struct.pack("<I", 0xA1234567):
            raise ValueError("RotTrans sampled FLAG before storing outputs")
    return count + 1


def transpose_cases(machines):
    count = 0
    for pattern, delta in itertools.product(range(5), range(-28, 37, 4)):
        for machine in machines:
            machine.reset(pattern=pattern)
            expected = bytearray(get(machine, WORK, 512))
            source, output = 128, 128 + delta
            first, second = struct.unpack_from("<2I", expected, source)
            word(expected, output + 4, first)
            word(expected, output, second)
            struct.pack_into("<H", expected, output, first & 65535)
            third, fourth = struct.unpack_from("<2I", expected, source + 8)
            word(expected, output + 12, third)
            word(expected, output + 8, fourth)
            struct.pack_into("<H", expected, output + 12, second & 65535)
            struct.pack_into("<H", expected, output + 8, third & 65535)
            last = struct.unpack_from("<H", expected, source + 16)[0]
            struct.pack_into("<H", expected, output + 4, fourth & 65535)
            struct.pack_into("<H", expected, output + 16, last)
            result = machine.call("TransposeMatrix", WORK + source, WORK + output)
            if (
                result & 0xFFFFFFFF != WORK + output
                or get(machine, WORK, 512) != expected
            ):
                raise ValueError(
                    f"transpose interleaving/retained fields differ: {pattern, delta}"
                )
        same([m.snapshot() for m in machines], (pattern, delta))
        count += 1
    return count


def nested_cases(machines):
    for machine in machines:
        machine.reset()
    expected_controls = []
    for frame in range(21):
        if frame < 20:
            expected_controls.append(machines[0].gte_control[:8])
        for machine in machines:
            put(
                machine,
                WORK + 32,
                struct.pack(
                    "<4h",
                    short(frame * 719),
                    short(frame * -1103),
                    short(frame * 313),
                    123,
                ),
            )
            machine.call("PushMatrix")
            machine.call("RotMatrixYXZ", WORK + 32, WORK + 64)
            machine.call("SetRotMatrix", WORK + 64)
            machine.call("SetTransMatrix", WORK + 64)
        same([m.snapshot() for m in machines], (frame, "push/rotate"))
    for frame in range(21):
        expected = expected_controls.pop() if expected_controls else None
        for machine in machines:
            machine.call("PopMatrix", 1)
            if expected and machine.gte_control[:8] != expected:
                raise ValueError("nested matrix stack did not restore caller controls")
        same([m.snapshot() for m in machines], (frame, "pop"))
    return 42


def camera_bank_cases(original, rebuilt, target, symbols, gp):
    from check_camera_terrain import CameraMachine
    import check_sdk_matrix as matrices

    base = 0x80011800
    table = original[
        symbols["SdkRotationTrig"] - base : symbols["SdkRotationTrig"] - base + 16384
    ]
    payload, routes = matrices.source_pack(target, table, False)
    sources = [
        (
            matrices.CODE,
            payload,
            [(symbols[n], at - matrices.CODE) for n, at in routes.items()],
        )
    ]
    machines = [
        CameraMachine(original, symbols=symbols, gp=gp),
        CameraMachine(rebuilt, symbols=symbols, gp=gp),
        CameraMachine(original, symbols=symbols, gp=gp, sources=sources),
    ]
    count = 0
    for name, pattern in itertools.product(matrices.SDK, range(5)):
        for lane, machine in enumerate(machines):
            put(machine, WORK, bytes((i * 31 + 57) & 255 for i in range(512)))
            put(machine, WORK + 96, matrix(pattern))
            put(machine, WORK + 192, matrix((pattern + 1) % 5))
            machine.control[:] = [0x12340000 + i for i in range(32)]
            machine.gte[:] = [0x23450000 + i for i in range(32)]
            machine.call(
                routes[name] if lane == 2 else symbols[name],
                WORK + 96,
                WORK + 192,
                WORK + 320,
            )
        same(
            [(get(m, WORK, 512), m.control[:], m.gte[:]) for m in machines],
            ("camera register bank", name, pattern),
        )
        count += 1
    return count


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    for target in ("game.exe", "trial.exe"):
        original, rebuilt = verified_images(target, specs)
        symbols, gp = bindings(target), int(specs[target]["gp"], 0)
        source = source_pack(target, original)
        machines = [
            StackMachine(original, symbols, gp),
            StackMachine(rebuilt, symbols, gp),
            StackMachine(original, symbols, gp, source),
        ]
        for label, check in (
            ("stack/fault", stack_cases),
            ("live ordering", live_cases),
            ("transform/flags", transform_cases),
            ("transpose/aliases", transpose_cases),
            ("nested calls", nested_cases),
        ):
            print(
                f"{target}: {check(machines)} {label} cases pass retail/rebuilt/independent source",
                flush=True,
            )
        if not all(machines[0].entries[n] for n in ENTRIES) or any(
            m.entries != machines[0].entries for m in machines[1:]
        ):
            raise ValueError("matrix stack entries were not exercised equally")
        print(
            f"{target}: {camera_bank_cases(original, rebuilt, target, symbols, gp)} camera register-bank regressions pass",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
