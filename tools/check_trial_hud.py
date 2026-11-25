#!/usr/bin/env python3
"""Check trial HUD source, retained timers, prompts and sprite ownership.

Retail, rebuilt and independent C/drafts run with bounded sprite/quad, item-strip,
audio and file/TIM replies. Pointer relocation and sprite-template arithmetic
execute. Authored resources and carried frames are CPU evidence, not GPU pixels
or ordinary play.
"""

from collections import Counter
import itertools
import json
import struct

import unicorn
from unicorn import mips_const as mips

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, word, run
from check_effect_resources import template
from check_geometry import ROOT, SOURCE_ARENA, short, signed
from check_graphics import get, put
from check_hud import HudTrap, number_check, seed, snapshot
from check_map_models import owned
from check_map_objects import number
from check_motion import divide
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_engine import bindings
from check_water_effects import peek

ACTORS, FILE, IMAGES = 0x80120000, 0x80100008, 0x80101008
ENTRIES = (
    "InitTrialMissionHud",
    "ResetTrialFailurePrompt",
    "DrawTrialFailurePrompt",
    "ShowTrialTimeNotice",
    "DrawTrialClock",
    "DrawTrialMissionTimer",
    "DrawTrialTimeNotice",
    "DrawTrialMissionHud",
    "DrawHudNumber",
    "ShowActorHealth",
)
TRAPS = {0x80044BFC: ("player", 7), 0x80045118: ("enemy", 7)}
SPRITES = (
    "TrialClockSprite",
    "TrialEnemyCountSprites",
    "TrialObjectiveSprite",
    "TrialTimeNoticeTemplate",
    "TrialTimeNoticeSprite",
    "TrialTimeLimitSprite",
    "TrialPromptLabelSprite",
    "TrialPromptActionSprite",
    "TrialPromptSprite",
    "TrialFailureIntroSprite",
    "TrialFailureChoiceSprite",
    "HudDigit",
    "HudPlayerFrame",
    "HudPlayerFill",
    "HudEnemyFrame",
    "HudEnemyFill",
)
TIMERS = ("TrialTimeNoticeTicks", "TrialFailurePromptTicks", "TrialDisplayedTicks")


def sources(symbols):
    units = json.loads((ROOT / "config/units.json").read_text())["trial.exe"]
    selected = [
        u
        for u in units
        if u["source"].startswith("src/trial.exe/hud_")
        or {
            "InitEffectSprite",
            "RelocatePointerBundle",
            "DrawItemHud",
            "FindActorItem",
            "DrawPickupNotifications",
        }.intersection(u.get("functions", ()))
    ]
    selected += [
        dict(
            source="nonmatching/trial.exe/hud_init.c",
            start="0x32a04",
            size=952,
            functions=["InitTrialMissionHud"],
            gp_externs=list(TIMERS),
        ),
        dict(
            source="nonmatching/trial.exe/hud_clock.c",
            start="0x33044",
            size=492,
            functions=["DrawTrialClock"],
        ),
    ]
    result, at = [], SOURCE_ARENA
    for unit in selected:
        code = compile_fixture(
            ROOT / unit["source"], at, unit.get("gp_externs", ()), target="trial.exe"
        )
        assert len(code) == unit["size"], (unit["source"], len(code))
        original = 0x80011800 + int(unit["start"], 0)
        result.append(
            (
                at,
                code,
                [
                    (symbols[name], symbols[name] - original)
                    for name in unit["functions"]
                ],
            )
        )
        at = (at + len(code) + 15) & ~15
    return result


class HudMachine(ThinkingMachine):
    def __init__(self, image, symbols, code=()):
        super().__init__(image, gp=0x80083A44, sqrt_address=symbols["SquareRoot0"])
        self.symbols = symbols
        self.events, self.mutations = [], {}
        self.entries, self.indices = Counter(), Counter()
        self.bounded_items, self.bounded_numbers = True, False
        self.routes = {}
        for address, payload, entries in code:
            self.load_source(address, payload, entries)
            self.routes.update(
                (original, address + offset) for original, offset in entries
            )
        self.canonical = {new: old for old, new in self.routes.items()}
        self.traps = dict(TRAPS)
        if code:
            draw = self.routes[symbols["DrawTrialMissionHud"]]
            self.traps.update(
                (draw + at - symbols["DrawTrialMissionHud"], trap)
                for at, trap in TRAPS.items()
            )
        self.names = {symbols[name]: name for name in ENTRIES}
        self.names.update(
            {
                symbols[name]: name
                for name in (
                    "DrawSprite",
                    "DrawFlatQuad",
                    "DrawItemHud",
                    "PlaySoundEffect",
                    "LoadFile",
                    "LoadTimImage",
                    "vfree",
                    "RelocatePointerBundle",
                    "InitEffectSprite",
                    "FindActorItem",
                    "SelectActorItem",
                    "CountActorItems",
                    "DrawPickupNotifications",
                    "NotifyItemPickup",
                )
            }
        )
        for at in {*self.names, *self.routes, *self.canonical, *self.traps}:
            self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.observe, begin=at, end=at)

    def emit(self, event):
        index = self.indices[event[0]]
        self.indices[event[0]] += 1
        self.events.append(event)
        for address, data in self.mutations.get((event[0], index), ()):
            put(self, address, data)

    def observe(self, cpu, address, size, data):
        if address in self.routes:
            cpu.reg_write(mips.UC_MIPS_REG_PC, self.routes[address])
            return
        if address in self.traps:
            self.emit(("trap", *self.traps[address]))
            raise HudTrap(*self.traps[address])
        address = self.canonical.get(address, address)
        name = self.names.get(address)
        if name is None:
            return
        self.entries[address] += 1
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        result = 0
        if name == "DrawHudNumber" and self.bounded_numbers:
            self.emit(
                (
                    "number",
                    signed(args[0]),
                    short(args[1]),
                    short(args[2]),
                    signed(cpu.reg_read(mips.UC_MIPS_REG_A3)),
                )
            )
            cpu.reg_write(mips.UC_MIPS_REG_V0, 0)
            cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))
            return
        if name == "CountActorItems":
            self.emit(("count", *args))
            return
        if name in ENTRIES:
            return
        if name == "DrawSprite":
            self.emit(("sprite", args[0], short(args[1]), get(self, args[0], 36)))
        elif name == "DrawFlatQuad":
            self.emit(
                (
                    "quad",
                    args[0],
                    signed(args[1]),
                    short(args[2]),
                    get(self, args[0], 24),
                )
            )
        elif name == "DrawItemHud":
            self.emit(("items",))
            if not self.bounded_items:
                return
        elif name == "FindActorItem":
            self.emit(
                (
                    "find",
                    args[0],
                    args[1] & 255,
                    signed(args[2]),
                    signed(cpu.reg_read(mips.UC_MIPS_REG_A3)),
                )
            )
            return
        elif name == "SelectActorItem":
            self.emit(("select", args[0], signed(args[1])))
            return
        elif name == "DrawPickupNotifications":
            self.emit(("notifications",))
            return
        elif name == "NotifyItemPickup":
            self.emit(("pickup", signed(args[0])))
            return
        elif name == "PlaySoundEffect":
            self.emit(("sound", *map(signed, args[:2])))
        elif name == "LoadFile":
            assert args[0] == self.symbols["TrialHudArchivePath"]
            self.emit(("file", args[0]))
            result = FILE
        elif name == "LoadTimImage":
            assert args[0] in range(IMAGES, IMAGES + 11 * 64, 64)
            self.emit(("image", args[0]))
            result = args[0]
        elif name == "vfree":
            self.emit(("free", args[0]))
        elif name == "RelocatePointerBundle":
            self.emit(("bundle", args[0]))
            return
        elif name == "InitEffectSprite":
            self.emit(("template", *args))
            return
        cpu.reg_write(mips.UC_MIPS_REG_V0, result)
        cpu.reg_write(mips.UC_MIPS_REG_PC, cpu.reg_read(mips.UC_MIPS_REG_RA))


def setup(s):
    state = owned(
        (),
        (
            (s["HudAwarenessIcons"] - 8, 0x39C),
            (s["HudPulse"] - 8, 0x40),
            (s["TrialMissionHeaderData"] - 8, 0x21C),
            (s["ActorRadarValue"] - 8, 20),
            (s["GameTick"] - 8, 20),
            (ACTORS - 8, 0x1010),
            (FILE - 8, 0x100),
            (IMAGES - 8, 11 * 64 + 16),
        ),
    )
    for name in SPRITES:
        at = s[name]
        half(state, at + 8, 24)
        half(state, at + 10, 16)
        patch(state, at + 20, bytes((128, 128, 128)))
        patch(state, at + 24, struct.pack("<4Hi", 12, 8, 4096, 4096, 0))
    patch(state, s["HudTrackedActors"], bytes(20))
    patch(state, s["HudHealthTimers"], bytes(20))
    word(state, s["PlayerActor"], ACTORS)
    word(state, s["HudPulse"], 0)
    word(state, s["ActorRadarValue"], -32768)
    word(state, s["GameTick"], 0)
    word(state, s["TrialElapsedTicks"], 0)
    half(state, s["TrialRemainingEnemies"], 0)
    half(state, s["TrialMissionHeaderData"] + 0x206, 0)
    half(state, s["TrialMissionHeaderData"] + 0x20A, 0)
    for name in TIMERS:
        word(state, s[name], 0)
    for i in range(8):
        at = ACTORS + i * 0x200
        word(state, at, 0)
        patch(state, at + 4, bytes((i * 32, 0, 0, 100)))
        patch(state, at + 8, struct.pack("<2h", 100, 100))
    return state


class Expected:
    def __init__(self, state, symbols, mutations=None):
        self.state, self.s = state, symbols
        self.events, self.indices, self.mutations = [], Counter(), mutations or {}

    def read(self, at, fmt="<i"):
        return number(self.state, at, fmt)

    def byte(self, at, value):
        patch(self.state, at, bytes((value & 255,)))

    def color(self, at, value):
        patch(self.state, at + 20, bytes((value & 255,)) * 3)

    def emit(self, event):
        index = self.indices[event[0]]
        self.indices[event[0]] += 1
        self.events.append(event)
        for at, data in self.mutations.get((event[0], index), ()):
            patch(self.state, at, data)

    def sprite(self, at):
        self.emit(("sprite", at, 1, bytes(peek(self.state, at, 36))))

    def clock(self, x, y, ticks):
        at = self.s["TrialClockSprite"]

        def q(divisor):
            return divide(signed(ticks), divisor)

        digits = [
            q(18000) - divide(q(18000), 10) * 10,
            q(1800) - q(18000) * 10,
            10,
            q(300) - q(1800) * 6,
            q(30) - q(300) * 10,
            11,
            q(3) - q(30) * 10,
        ]
        half(self.state, at + 4, x)
        half(self.state, at + 6, y)
        u, v = peek(self.state, at + 14, 2)
        if not digits[0]:
            half(self.state, at + 4, x + 12)
            digits = digits[1:]
        for digit in digits:
            self.byte(at + 15, v + digit * self.read(at + 10, "<H"))
            self.sprite(at)
            half(self.state, at + 4, self.read(at + 4, "<h") + 12)
        patch(self.state, at + 14, bytes((u, v)))

    def notice_start(self, event):
        s = self.s
        extra = 64 if self.read(s["TrialMissionHeaderData"] + 0x20A, "<h") > 0 else 0
        self.byte(
            s["TrialTimeNoticeSprite"] + 15,
            self.read(s["TrialTimeNoticeTemplate"] + 15, "<B") + (event << 4) + extra,
        )
        self.color(s["TrialTimeNoticeSprite"], 128)
        word(self.state, s["TrialTimeNoticeTicks"], 128)
        self.emit(("sound", 1, 127))

    def notice_draw(self):
        s = self.s
        ticks = self.read(s["TrialTimeNoticeTicks"])
        if ticks > 0:
            ticks -= 1
            word(self.state, s["TrialTimeNoticeTicks"], ticks)
            if ticks >= 120:
                scale = ((ticks & 65535) - 120) * 1024 + 4096
                patch(
                    self.state,
                    s["TrialTimeNoticeSprite"] + 28,
                    struct.pack("<2h", short(scale), short(scale)),
                )
            elif ticks < 64:
                self.color(s["TrialTimeNoticeSprite"], (ticks & 255) * 2)
            self.sprite(s["TrialTimeNoticeSprite"])

    def timer(self):
        s = self.s
        ticks = self.read(s["TrialElapsedTicks"])
        word(self.state, s["TrialDisplayedTicks"], ticks)
        if self.read(s["TrialMissionHeaderData"] + 0x20A, "<h") > 0:
            self.sprite(s["TrialTimeLimitSprite"])
            ticks = max(
                0,
                signed(
                    self.read(s["TrialMissionHeaderData"] + 0x20A, "<h") * 30
                    - self.read(s["TrialDisplayedTicks"])
                ),
            )
        else:
            ticks = min(ticks, 107999)
        self.clock(-36, -100, ticks)
        if self.read(s["TrialMissionHeaderData"] + 0x206, "<H") & 16:
            self.sprite(s["TrialObjectiveSprite"])
        self.notice_draw()

    def failure_reset(self, unused=0):
        self.color(self.s["TrialFailureIntroSprite"], 128)
        word(self.state, self.s["TrialFailurePromptTicks"], 180)
        word(self.state, self.s["TrialTimeNoticeTicks"], 0)

    def failure_draw(self):
        s = self.s
        label, action = s["TrialPromptLabelSprite"], s["TrialPromptActionSprite"]
        label_v, action_v = self.read(label + 15, "<B"), self.read(action + 15, "<B")
        self.timer()
        ticks = self.read(s["TrialFailurePromptTicks"])
        chosen = s["TrialFailureChoiceSprite"]
        if ticks > 0:
            ticks -= 1
            word(self.state, s["TrialFailurePromptTicks"], ticks)
            if ticks < 32:
                self.color(chosen, (32 - (ticks & 255)) * 4)
            else:
                chosen = s["TrialFailureIntroSprite"]
                if ticks < 64:
                    self.color(chosen, ((ticks & 255) - 32) * 4)
        self.sprite(chosen)
        x = -(self.read(label + 8, "<H") + self.read(action + 8, "<H") + 8)
        for index, (at, v) in enumerate(
            (
                (label, label_v),
                (action, action_v - 128),
                (label, label_v + 16),
                (action, action_v + 112),
            )
        ):
            if index == 2:
                x += 4
            half(self.state, at + 4, x + (self.read(at + 8, "<H") >> 1))
            if index < 2:
                half(self.state, at + 6, 100)
            self.byte(at + 15, v)
            self.sprite(at)
            x += self.read(at + 8, "<H")
        self.byte(label + 15, label_v)
        self.byte(action + 15, action_v)

    def initialize(self):
        s, state = self.s, self.state
        for at, x, y in (
            (s["HudPlayerFrame"], -100, 82),
            (s["HudPlayerFill"], -87, 88),
            (s["HudEnemyFrame"], -120, -86),
            (s["HudEnemyFill"], -120, -86),
            *((s["HudAwarenessIcons"] + i * 36, -130, 85) for i in range(4)),
        ):
            patch(state, at + 4, struct.pack("<2h", x, y))
        patch(state, s["HudTrackedActors"], bytes(20))
        patch(state, s["HudHealthTimers"], bytes(20))
        for at, color in (
            (s["HudQuad"], (0, 0, 1)),
            (s["HudBreathQuad"], (32, 64, 128)),
        ):
            patch(state, at + 3, bytes((5, *color, 0x28)))
        self.emit(("file", s["TrialHudArchivePath"]))
        self.emit(("bundle", FILE))
        for i in range(11):
            word(state, FILE + 4 + i * 4, IMAGES + i * 64)
        word(state, FILE, 0x8000000B)
        for i, destination in enumerate(
            (
                s["TrialClockSprite"],
                s["TrialEnemyCountSprites"],
                s["TrialEnemyCountSprites"] + 36,
                s["TrialObjectiveSprite"],
                s["TrialTimeNoticeTemplate"],
                s["TrialTimeLimitSprite"],
                s["TrialPromptLabelSprite"],
                s["TrialPromptActionSprite"],
                s["TrialPromptSprite"],
                s["TrialFailureChoiceSprite"],
                s["TrialFailureIntroSprite"],
            )
        ):
            descriptor = IMAGES + i * 64
            blend = 5 if i == 4 else 0
            self.emit(("image", descriptor))
            self.emit(("template", destination, descriptor, blend))
            patch(
                state,
                destination,
                template(
                    peek(state, destination, 36),
                    s["InitEffectSprite"],
                    peek(state, descriptor, 28),
                    blend,
                    s,
                ),
            )
            if i in (0, 4, 6):
                height = self.read(destination + 10, "<H") // {0: 12, 4: 8, 6: 5}[i]
                half(state, destination + 10, height)
                half(state, destination + 26, height >> 1)
            if i in (3, 4, 5, 9, 10):
                x, y = {
                    3: (100, -98),
                    4: (0, -72),
                    5: (-90, -98),
                    9: (0, -40),
                    10: (0, -40),
                }[i]
                patch(state, destination + 4, struct.pack("<2h", x, y))
            if i == 4:
                patch(state, s["TrialTimeNoticeSprite"], peek(state, destination, 36))
            if i == 7:
                half(state, destination + 10, 16)
                half(state, destination + 26, 8)
        self.emit(("free", FILE))
        for name in TIMERS:
            word(state, s[name], 0)


def scalar_case(machines, s, state, name, args, operation, mutations=None):
    seed(machines, state, mutations)
    expected = Expected(state, s, mutations)
    getattr(expected, operation)(*args)
    run(machines, state, s[name], args, events=expected.events)


def check_scalars(machines, s):
    count = 0
    for ticks, position, height in itertools.product(
        (
            -2147483648,
            -18001,
            -18000,
            -301,
            -1,
            0,
            1,
            2,
            3,
            29,
            30,
            299,
            300,
            1799,
            1800,
            17999,
            18000,
            107999,
            108000,
            2147483647,
        ),
        ((0, 0), (32767, -32768)),
        (0, 16, 65535),
    ):
        state = setup(s)
        half(state, s["TrialClockSprite"] + 10, height)
        scalar_case(machines, s, state, "DrawTrialClock", (*position, ticks), "clock")
        count += 1
    for limit, event in itertools.product(
        (-32768, -1, 0, 1, 32767), (-65537, -32768, -1, 0, 1, 4, 15, 65537)
    ):
        state = setup(s)
        half(state, s["TrialMissionHeaderData"] + 0x20A, limit)
        scalar_case(machines, s, state, "ShowTrialTimeNotice", (event,), "notice_start")
        count += 1
    for ticks in (
        -2147483648,
        -1,
        0,
        1,
        2,
        31,
        32,
        33,
        63,
        64,
        65,
        119,
        120,
        121,
        127,
        128,
        129,
        180,
        65535,
        2147483647,
    ):
        for name, operation, timer in (
            ("DrawTrialTimeNotice", "notice_draw", "TrialTimeNoticeTicks"),
            ("DrawTrialFailurePrompt", "failure_draw", "TrialFailurePromptTicks"),
        ):
            state = setup(s)
            word(state, s[timer], ticks)
            scalar_case(machines, s, state, name, (), operation)
            count += 1
    for limit, ticks, flags in itertools.product(
        (-32768, -1, 0, 1, 30, 32767),
        (-2147483648, -1, 0, 29, 30, 899, 900, 107999, 108000, 2147483647),
        (0, 16),
    ):
        state = setup(s)
        half(state, s["TrialMissionHeaderData"] + 0x20A, limit)
        half(state, s["TrialMissionHeaderData"] + 0x206, flags)
        word(state, s["TrialElapsedTicks"], ticks)
        word(state, s["TrialTimeNoticeTicks"], 64)
        scalar_case(machines, s, state, "DrawTrialMissionTimer", (), "timer")
        count += 1
    # Supplied draw callbacks mutate fields that subsequent draws reload; the
    # clock and prompt retain their original cached UV values.
    changes = {
        ("sprite", 0): [
            (s["TrialClockSprite"] + 10, struct.pack("<H", 31)),
            (s["TrialClockSprite"] + 14, b"\x91\x83"),
        ],
        ("sprite", 1): [
            (s["TrialPromptLabelSprite"] + 8, struct.pack("<H", 65535)),
            (s["TrialPromptActionSprite"] + 8, struct.pack("<H", 1)),
        ],
    }
    for name, args, operation in (
        ("DrawTrialClock", (32767, 1, 18000), "clock"),
        ("DrawTrialFailurePrompt", (), "failure_draw"),
        ("DrawTrialMissionTimer", (), "timer"),
    ):
        scalar_case(machines, s, setup(s), name, args, operation, changes)
        count += 1
    return count


def archive_state(s, variation):
    state = setup(s)
    word(state, FILE, 11)
    for i in range(11):
        word(state, FILE + 4 + i * 4, IMAGES + i * 64 - FILE - 4)
        height = (0, 1, 4, 5, 7, 8, 11, 12, 127, 128, 32768, 65535)[variation]
        patch(
            state,
            IMAGES + i * 64,
            struct.pack(
                "<IhhHHIhhHHI",
                (variation + i) % 3,
                short(variation * 137 - i * 71),
                short(variation * 101 - i * 43),
                (i * 4999 + variation) & 65535,
                height,
                0x801E0000,
                -7 + i * 33,
                511 - i * 27,
                16,
                1,
                0x801F0000,
            ),
        )
    word(state, s["HudPulse"], -2147483648 + variation)
    for i, name in enumerate(TIMERS):
        word(state, s[name], i + 1)
    return state


def check_initializers(machines, s):
    for variation in range(12):
        scalar_case(
            machines,
            s,
            archive_state(s, variation),
            "InitTrialMissionHud",
            (),
            "initialize",
        )
    for unused in (-65537, -32768, -1, 0, 1, 32767, 65537):
        state = setup(s)
        for name in TIMERS:
            word(state, s[name], 0x7FFFFFFF)
        scalar_case(
            machines, s, state, "ResetTrialFailurePrompt", (unused,), "failure_reset"
        )
    return 19


def check_numbers(machines, s):
    count = 0
    for value, position, base, priority in itertools.product(
        (-2147483648, -1001, -10, -1, 0, 1, 9, 10, 1001, 2147483647),
        ((-32768, 32767), (0, 0), (65539, -65537)),
        (0, 252),
        (-32768, 65537),
    ):
        number_check(
            machines,
            value,
            *position,
            base,
            priority,
            state=setup(s),
            digit=s["HudDigit"],
            entry=s["DrawHudNumber"],
        )
        count += 1
    for value in (0, 10, -2147483648):
        for index in range(4):
            mutations = {
                ("sprite", index): [
                    (s["HudDigit"] + 4, struct.pack("<2h", -2345, 32767)),
                    (s["HudDigit"] + 14, b"\x59"),
                    (s["HudDigit"] + 20, b"\x12\x34\x56\x78"),
                ]
            }
            number_check(
                machines,
                value,
                32767,
                -32768,
                249,
                -65535,
                mutations,
                state=setup(s),
                digit=s["HudDigit"],
                entry=s["DrawHudNumber"],
            )
            count += 1
    return count


def check_ownership(machines, s):
    cases = [(0b10111, ACTORS, kind) for kind in range(256)]
    cases += [
        (mask, actor, 0xE1)
        for mask, actor in itertools.product(range(32), (0, ACTORS, ACTORS + 0x600))
    ]
    for mask, actor, kind in cases:
        state = setup(s)
        slots = [ACTORS + (i + 1) * 0x200 if mask & (1 << i) else 0 for i in range(5)]
        for i, slot in enumerate(slots):
            word(state, s["HudTrackedActors"] + 4 * i, slot)
            word(state, s["HudHealthTimers"] + 4 * i, i - 2)
        if actor:
            patch(state, actor + 4, bytes((kind,)))
        seed(machines, state)
        if actor not in slots and 0 in slots:
            i = slots.index(0)
            word(state, s["HudTrackedActors"] + 4 * i, actor)
            word(state, s["HudHealthTimers"] + 4 * i, 300)
        run(machines, state, s["ShowActorHealth"], (actor,))
    return len(cases)


def compare_call(machines, state, entry, args=(), *, trap=None, expected=None):
    results = []
    for machine in machines:
        machine.events.clear()
        machine.entries.clear()
        machine.indices.clear()
        try:
            machine.checked_call(entry, *args)
        except HudTrap as actual:
            if actual.args != trap:
                raise
        else:
            if trap:
                raise ValueError("HUD omitted its zero-maximum-health trap")
        results.append(snapshot(machine, state))
    if any(result != results[0] for result in results[1:]):
        raise ValueError(f"trial HUD guarded state/calls/entries differ at {entry:#x}")
    if expected and (
        results[0][0] != expected.state or results[0][1] != expected.events
    ):
        raise ValueError(f"trial HUD carried scalar expectation differs at {entry:#x}")
    return results[0]


def check_draws(machines, s):
    cases = list(
        itertools.product(
            (-32768, -100, -1, 0, 1, 13, 100, 32767), (-32768, -1, 1, 100, 32767)
        )
    )
    pulses = (-2147483648, -1, 0, 1, 15, 16, 30, 31, 2147483647)
    radars = (-32768, -3, -2, -1, 0, 1, 100, 32767)
    timers = (-2147483648, -1, 0, 1, 2, 300, 2147483647)
    breaths = (0, 1, 50, 99, 100, 101, 255)
    for i, (health, maximum) in enumerate(cases):
        state = setup(s)
        pulse, radar, timer = (
            pulses[i % len(pulses)],
            radars[i % len(radars)],
            timers[i % len(timers)],
        )
        for actor in (ACTORS, ACTORS + 0x200):
            patch(state, actor + 8, struct.pack("<2h", health, maximum))
            word(state, actor, 256 if i & 1 else 0)
        patch(state, ACTORS + 7, bytes((breaths[i % len(breaths)],)))
        word(state, s["HudPulse"], pulse)
        word(state, s["ActorRadarValue"], radar)
        word(state, s["HudTrackedActors"], ACTORS + 0x200)
        word(state, s["HudHealthTimers"], timer)
        seed(machines, state)
        after, _, _ = compare_call(machines, state, s["DrawTrialMissionHud"])
        if (
            number(after, s["HudPlayerFill"] + 8, "<H")
            != divide(health * 57, maximum) & 65535
        ):
            raise ValueError(
                "trial HUD lost signed player health division/width narrowing"
            )
        if (
            number(after, s["HudEnemyFill"] + 8, "<H")
            != (divide(health * 50, maximum) + 3) & 65535
        ):
            raise ValueError(
                "trial HUD lost signed enemy health division/width narrowing"
            )
        assert number(after, s["HudTrackedActors"], "<I") == (
            0 if timer == 1 else ACTORS + 0x200
        )
        assert number(after, s["HudHealthTimers"], "<i") == (
            timer - 1 if timer > 0 else timer
        )
        pulse = signed(
            pulse
            + (
                0
                if radar == -32768
                else 2
                if radar == 0
                else 4
                if radar in (-1, -2)
                else 1
            )
        )
        assert number(after, s["HudPulse"], "<i") == (0 if pulse > 30 else pulse)
    count = len(cases)
    for flags, remaining, tick in itertools.product(
        (0, 2, 18, 3), (-32768, -6, -1, 0, 1, 4, 5, 6, 14, 32767), (0, 2)
    ):
        state = setup(s)
        half(state, s["TrialMissionHeaderData"] + 0x206, flags)
        half(state, s["TrialRemainingEnemies"], remaining)
        word(state, s["GameTick"], tick)
        seed(machines, state)
        _, events, _ = compare_call(machines, state, s["DrawTrialMissionHud"])
        selected = s["TrialEnemyCountSprites"] + (tick & 2) * 18
        icons = [
            event
            for event in events
            if event[0] == "sprite"
            and event[1]
            in (s["TrialEnemyCountSprites"], s["TrialEnemyCountSprites"] + 36)
        ]
        groups, remainder = divide(remaining, 5), remaining - divide(remaining, 5) * 5
        expected = (int(groups > 0) + max(remainder, 0)) if flags & 15 == 2 else 0
        assert len(icons) == expected
        for index, event in enumerate(icons):
            assert event[1] == selected
            first_group = groups > 0 and index == 0
            x = (
                -40
                + (18 if groups > 0 and index else 0)
                + 12 * (index - int(groups > 0 and index > 0))
            )
            assert struct.unpack_from("<2h", event[3], 4) == (x, 88)
            assert event[3][20] == (255 if first_group else 127)
            assert struct.unpack_from("<2h", event[3], 28) == (4096, 4096)
        count += 1
    mutations = {
        ("items", 0): [
            (s["PlayerActor"], struct.pack("<I", ACTORS + 0x400)),
            (ACTORS + 0x407, b"\x32"),
        ],
        ("sprite", 0): [(ACTORS + 0x408, struct.pack("<2h", -23, 99))],
        ("sprite", 1): [
            (s["ActorRadarValue"], struct.pack("<i", -3)),
            (s["HudPulse"], struct.pack("<i", 15)),
        ],
        ("quad", 0): [(s["HudTrackedActors"], struct.pack("<I", ACTORS + 0x600))],
        ("sprite", 15): [(s["TrialRemainingEnemies"], struct.pack("<h", 9))],
    }
    state = setup(s)
    half(state, s["TrialMissionHeaderData"] + 0x206, 18)
    half(state, s["TrialRemainingEnemies"], 6)
    word(state, s["HudHealthTimers"], 1)
    seed(machines, state, mutations)
    compare_call(machines, state, s["DrawTrialMissionHud"])
    count += 1
    for actor, side in ((ACTORS, "player"), (ACTORS + 0x200, "enemy")):
        state = setup(s)
        half(state, actor + 10, 0)
        word(state, s["HudTrackedActors"], ACTORS + 0x200)
        seed(machines, state)
        compare_call(machines, state, s["DrawTrialMissionHud"], trap=(side, 7))
    return count, 2


def check_carried(machines, s):
    state = archive_state(s, 9)
    seed(machines, state)
    calls, frames, entries = 0, 0, Counter()

    def step(name, args=(), scalar=None):
        nonlocal state, calls
        expected = (
            Expected({at: bytearray(data) for at, data in state.items()}, s)
            if scalar
            else None
        )
        if expected:
            getattr(expected, scalar)(*args)
        regions, _, invoked = compare_call(
            machines, state, s[name], args, expected=expected
        )
        state = {at: bytearray(data) for at, data in regions.items()}
        entries.update(invoked)
        calls += 1

    step("InitTrialMissionHud", scalar="initialize")
    half(state, s["TrialMissionHeaderData"] + 0x206, 18, machines)
    half(state, s["TrialMissionHeaderData"] + 0x20A, 30, machines)
    word(state, s["HudPulse"], 0, machines)
    for i in range(5):
        step("ShowActorHealth", (ACTORS + (i + 1) * 0x200,))
    step("ShowTrialTimeNotice", (2,), "notice_start")
    for frame in range(302):
        word(state, s["TrialElapsedTicks"], frame * 5, machines)
        word(state, s["GameTick"], frame, machines)
        half(state, s["TrialRemainingEnemies"], max(0, 14 - frame // 22), machines)
        word(
            state, s["ActorRadarValue"], (0, -1, -2, 37, -32768)[frame // 64], machines
        )
        if frame == 128:
            assert number(state, s["TrialTimeNoticeTicks"], "<i") == 0
            half(state, s["TrialMissionHeaderData"] + 0x20A, 0, machines)
            step("ShowTrialTimeNotice", (3,), "notice_start")
        step("DrawTrialMissionHud")
        frames += 1
        for i in range(5):
            assert number(state, s["HudHealthTimers"] + i * 4, "<i") == max(
                0, 299 - frame
            )
            assert number(state, s["HudTrackedActors"] + i * 4, "<I") == (
                ACTORS + (i + 1) * 0x200 if frame < 299 else 0
            )
    assert number(state, s["TrialTimeNoticeTicks"], "<i") == 0
    step("ResetTrialFailurePrompt", (7,), "failure_reset")
    for frame in range(182):
        word(state, s["TrialElapsedTicks"], 18000 + frame, machines)
        step("DrawTrialFailurePrompt", scalar="failure_draw")
        frames += 1
        assert number(state, s["TrialFailurePromptTicks"], "<i") == max(0, 179 - frame)
    assert all(entries[s[name]] for name in ENTRIES)
    assert (
        entries[s["InitEffectSprite"]] == 11
        and entries[s["RelocatePointerBundle"]] == 1
    )
    return calls, frames


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("trial.exe", specs)
    s = bindings()
    machines = [HudMachine(image, s) for image in (original, rebuilt)]
    machines.append(HudMachine(rebuilt, s, sources(s)))
    for label, check in (
        ("initialization", check_initializers),
        ("clock/timer/prompts", check_scalars),
        ("numbers", check_numbers),
        ("health ownership", check_ownership),
    ):
        print(f"Trial HUD {label}: {check(machines, s)} owned cases pass", flush=True)
    draws, traps = check_draws(machines, s)
    print(
        f"Trial HUD drawing: {draws} guarded cases / {traps} division traps pass",
        flush=True,
    )
    calls, frames = check_carried(machines, s)
    print(
        f"Trial HUD carried lifetime: {calls} calls / {frames} frames pass", flush=True
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
