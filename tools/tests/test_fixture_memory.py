from pathlib import Path
import struct
import sys
import unittest

from unicorn import mips_const as mips

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_geometry import SOURCE_ARENA, SOURCE_CAPACITY, Machine
from check_graphics import get, put
from check_memory import read, write


class IndependentSourceMemoryTest(unittest.TestCase):
    def test_code_and_constants_above_old_limit_keep_ram_gp_and_calls(self):
        machine = Machine(bytes(2052))
        entry = SOURCE_ARENA + 0x20000
        constant = entry + 0x80
        words = (
            0x27BDFFF0,  # addiu sp, sp, -16
            0xAFBF000C,  # sw ra, 12(sp)
            0x8F840000,  # lw a0, 0(gp)
            0x0C004400,  # jal 80011000
            0,
            0x3C030000 | (constant >> 16),
            0x34630000 | (constant & 0xFFFF),
            0x8C630000,  # lw v1, 0(v1)
            0,
            0x00431021,  # addu v0, v0, v1
            0x8FBF000C,  # lw ra, 12(sp)
            0x27BD0010,
            0x03E00008,
            0,
        )
        code = struct.pack("<14I", *words).ljust(0x80, b"\x00") + struct.pack("<I", 5)
        helper = struct.pack("<2I", 0x03E00008, 0x24820007)
        machine.load_source(0x80011000, helper)
        write(machine, machine.gp, 10)
        alias = 0x80000000 | (entry & 0x1FFFFF)
        put(machine, alias, b"\xa5" * len(code))
        machine.load_source(entry, code)
        machine.load_source(entry + 0x1000, struct.pack("<I", 17))

        self.assertEqual(machine.call(entry), 22)
        self.assertEqual(machine.cpu.reg_read(mips.UC_MIPS_REG_SP), 0x801FF000)
        self.assertEqual(machine.cpu.reg_read(mips.UC_MIPS_REG_GP), machine.gp)
        self.assertEqual(get(machine, alias, len(code)), b"\xa5" * len(code))
        self.assertEqual(get(machine, entry, len(code)), code)
        self.assertEqual(read(machine, constant), (5,))
        self.assertEqual(read(machine, constant | 0x20000000), (5,))
        self.assertEqual(read(machine, machine.gp), (10,))
        self.assertEqual(get(machine, 0x80011000, len(helper)), helper)

    def test_source_bounds_fail_before_mapping_or_writing(self):
        machine = Machine(bytes(2052))
        put(machine, 0x80000000, b"\x71" * 16)
        for address in (
            SOURCE_ARENA + SOURCE_CAPACITY - 4,
            SOURCE_ARENA + SOURCE_CAPACITY,
            0x80200000,
            0x801FFFFC,
        ):
            with self.subTest(address=hex(address)), self.assertRaises(ValueError):
                machine.load_source(address, bytes(8))
        self.assertFalse(machine.source_mapped)
        self.assertEqual(get(machine, 0x80000000, 16), b"\x71" * 16)

    def test_existing_ram_sources_and_alias_helpers_are_unchanged(self):
        machine = Machine(bytes(2052))
        entry = 0x801A0000
        machine.load_source(entry, struct.pack("<2I", 0x03E00008, 0x24820007))
        self.assertEqual(machine.call(entry, 11), 18)
        self.assertFalse(machine.source_mapped)
        write(machine, 0x80010080, 0x12345678)
        for address in (0x10080, 0x80010080, 0xA0010080, 0x80210080):
            self.assertEqual(read(machine, address), (0x12345678,))

    def test_scratchpad_observations_match_cpu_without_aliasing_ram(self):
        machine = Machine(bytes(2052))
        machine.cpu.mem_map(0x1F800000, 0x1000)
        machine.load_source(
            0x80011000,
            struct.pack("<4I", 0x3C081F80, 0xAD0403FC, 0x03E00008, 0),
        )
        write(machine, 0x800003FC, 0x71696917)
        machine.call(0x80011000, 0x12345678)
        for address in (0x1F8003FC, 0x9F8003FC, 0xBF8003FC):
            self.assertEqual(read(machine, address), (0x12345678,))
        put(machine, 0x1F8003FC, struct.pack("<I", 0x76543210))
        self.assertEqual(machine.cpu.mem_read(0x1F8003FC, 4), b"\x10\x32\x54\x76")
        self.assertEqual(read(machine, 0x800003FC), (0x71696917,))


if __name__ == "__main__":
    unittest.main()
