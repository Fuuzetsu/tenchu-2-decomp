"""Bounded matrix COP2 arithmetic for complete retail/relocated SDK bodies.

Only rotation/translation transfers and the four used MVMVA variants are
modeled. Flags, timing, projection and other GTE operations remain outside it.
"""

import struct

from unicorn import mips_const as mips

# Complete extents exclude the four alignment bytes following each multiply
# and ApplyMatrixSV, and eight bytes following PopMatrix and RotTrans.
# ApplyMatrix ends immediately before the following body.
BODIES = {
    0x80070000: 164,
    0x800700A4: 164,
    0x800703A0: 40,
    0x80070150: 268,
    0x80073170: 268,
    0x80070260: 92,
    0x80073010: 352,
    0x80071B70: 80,
    0x800702C0: 48,
    0x800702F0: 32,
    0x800624C0: 268,
    0x80065520: 268,
    0x800625D0: 92,
    0x800653C0: 352,
    0x80064260: 80,
    0x800627A0: 48,
    0x800627D0: 32,
    0x80062370: 164,
    0x80062414: 164,
    0x80062880: 40,
}


def short(value):
    return ((value + 32768) & 65535) - 32768


def matrix_cop2(machine, cpu, address, size, data):
    instruction = struct.unpack("<I", cpu.mem_read(address & 0x1FFFFFFF, 4))[0]
    op = instruction >> 26
    rs, rt, rd = ((instruction >> shift) & 31 for shift in (21, 16, 11))
    if op in (0x32, 0x3A):
        at = (cpu.reg_read(mips.UC_MIPS_REG_0 + rs) + short(instruction)) & 0x1FFFFFFF
        if op == 0x32:
            value = struct.unpack("<I", cpu.mem_read(at, 4))[0]
            machine.gte_data[rt] = short(value) if rt == 1 else value
        else:
            cpu.mem_write(at, struct.pack("<I", machine.gte_data[rt] & 0xFFFFFFFF))
    elif op != 0x12:
        return
    elif rs == 6:
        value = cpu.reg_read(mips.UC_MIPS_REG_0 + rt)
        machine.gte_control[rd] = short(value) if rd == 4 else value
    elif rs == 4:
        value = cpu.reg_read(mips.UC_MIPS_REG_0 + rt)
        machine.gte_data[rd] = short(value) if rd in (1, 9, 10, 11) else value
    elif rs in (0, 2):
        bank = machine.gte_data if rs == 0 else machine.gte_control
        cpu.reg_write(mips.UC_MIPS_REG_0 + rt, bank[rd] & 0xFFFFFFFF)
    elif instruction in (0x4A41E012, 0x4A49E012, 0x4A486012, 0x4A480012):
        rotation = [
            short(value >> shift)
            for value in machine.gte_control[:5]
            for shift in (0, 16)
        ][:9]
        vector = (
            [
                short(machine.gte_data[0]),
                short(machine.gte_data[0] >> 16),
                short(machine.gte_data[1]),
            ]
            if instruction in (0x4A486012, 0x4A480012)
            else [short(machine.gte_data[index]) for index in (9, 10, 11)]
        )
        shift = 0 if instruction == 0x4A41E012 else 12
        for row in range(3):
            # Three signed-halfword products fit the 44-bit accumulator.
            value = sum(
                rotation[row * 3 + column] * vector[column] for column in range(3)
            )
            if instruction == 0x4A480012:
                translation = machine.gte_control[5 + row] & 0xFFFFFFFF
                if translation & 0x80000000:
                    translation -= 0x100000000
                value += translation << 12
                value = ((value + (1 << 43)) & ((1 << 44) - 1)) - (1 << 43)
            value >>= shift
            machine.gte_data[25 + row] = value & 0xFFFFFFFF
            machine.gte_data[9 + row] = max(-32768, min(32767, value))
    else:
        raise ValueError(f"unmodeled matrix COP2 instruction {instruction:#x}")
    cpu.reg_write(mips.UC_MIPS_REG_PC, address + 4)
