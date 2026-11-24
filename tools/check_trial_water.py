#!/usr/bin/env python3
"""Check trial water transitions and their actor/death/item handoff.

Scalar cases supply recovery, motion selection and presentation and check live
callback mutations. Carried dispatch executes actual recovery, actions, swimming,
death, collision cleanup and item drops; terrain, poses, animation selection/
timing, equipment and presentation remain supplied. This is not ordinary play.
"""

from collections import Counter
import itertools
import json
import struct

from check_actor_setup import read, write
from check_effect_pool import patch
from check_geometry import ROOT, short, signed
from check_graphics import get, put
from check_trial_actor_controls import action_state, names
from check_trial_actor_states import (
    ACTOR,
    CLIP,
    DIMENSIONS,
    OTHER,
    OUTPUT,
    POOL,
    RESOURCE,
    STRIDE,
    StateMachine,
    pool_state,
    prepare_pool,
    setup,
    state,
    terrain,
)
from check_trial_actors import REGIONS
from check_trial_camera import verified_images
from check_trial_engine import bindings, independent_sources, same
from check_water_effects import peek

WATER = "ControlCurrentActorWater"
CHANGE = "ChangeCurrentActorAction"
RECOVER = "RecoverCurrentActor"
SPLASH = "SpawnCurrentActorSplash"
VOICE = "PlayActorVoice"
DIMENSION = "GetModelDimensions"
HEALING = "SpawnActorHealing"
DEATH = "ControlCurrentActorDeath"


class WaterMachine(StateMachine):
    boundaries = StateMachine.boundaries | {
        WATER: 0,
        CHANGE: 2,
        RECOVER: 0,
        DEATH: 0,
        "ControlCurrentActorSwimming": 0,
        "RestoreActorBreath": 1,
    }

    def __init__(self, *args):
        self.entries = Counter()
        super().__init__(*args)

    def boundary(self, cpu, address, size, data):
        self.entries[self.leaf_names[address]] += 1
        super().boundary(cpu, address, size, data)


def owned(machine):
    s = machine.symbols
    regions = [(at - 8, size + 16) for at, size in REGIONS]
    regions += [
        (s["CurrentActor"] - 8, 64),
        (s["CurrentInput"] - 8, 22),
        (s["PlayerActor"] - 8, 20),
        (s["CameraMode"] - 8, 20),
        (s["ActorCollisions"] - 8, 64 * 48 + 16),
        (s["ActorCollisionCount"] - 8, 18),
    ]
    merged = []
    for at, size in sorted(regions):
        if merged and at <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], at + size)
        else:
            merged.append([at, at + size])
    return {at: bytearray(get(machine, at, end - at)) for at, end in merged}


class ExpectedWater:
    def __init__(self, initial, symbols, row, changes):
        self.memory = {at: bytearray(data) for at, data in initial.items()}
        self.s, self.row, self.changes = symbols, row, changes
        self.events, self.indices = [], Counter()

    def read(self, at, fmt="<I"):
        return struct.unpack(fmt, peek(self.memory, at, struct.calcsize(fmt)))[0]

    def store(self, at, fmt, value):
        patch(self.memory, at, struct.pack(fmt, value))

    def pointer(self, name):
        return self.read(self.s[name])

    def request(self):
        return self.read(self.s["CurrentAction"], "<h")

    def action(self, value, speed=None):
        self.store(self.s["CurrentAction"], "<h", short(value))
        if speed is not None:
            self.store(self.s["CurrentActionSpeed"], "<h", speed)

    def emit(self, name, *args):
        self.events.append(
            (
                name,
                tuple(value & 0xFFFFFFFF for value in args),
                (self.request(), self.read(self.s["CurrentActionSpeed"], "<h")),
            )
        )
        if name == CHANGE and self.row.get("apply_motion", True):
            self.store(self.pointer("CurrentActorMotion"), "<h", short(args[0]))
            self.store(self.pointer("CurrentActor") + 5, "<B", args[0] >> 8 & 255)
        elif name == RECOVER:
            self.action(self.row.get("recover_action", 0x100), 1)
        index = self.indices[name]
        self.indices[name] += 1
        for at, data in self.changes.get((name, index), ()):
            patch(self.memory, at, data)

    def water(self):
        actor = self.pointer("CurrentActor")
        kind = self.read(actor + 4, "<B")
        if kind == 0x75:
            return 0
        if self.read(actor + 8, "<h") == 0:
            if self.request() in (0xB08, 0xB0A):
                return 0
            self.action(0xB0A if kind & 0xF0 == 0x70 else 0xB08, 1)
            self.emit(CHANGE, self.request(), 1)
            motion = self.pointer("CurrentActorMotion")
            duration = self.read(self.read(motion + 12) + 2, "<H")
            self.store(motion + 2, "<h", short(duration - 1))
            self.emit(SPLASH, 1)
            return 1

        depth = self.read(self.s["CurrentWaterDepth"], "<i")
        action = self.request()
        actor_state = self.read(actor + 5, "<B")
        recover = depth == 0 and actor_state == 5
        restart = False
        if depth == 1:
            if action in (3, 0x103):
                self.action(0x500)
            elif action in (4, 0x104):
                self.action(0x501)
            elif action in range(0x530, 0x538):
                self.store(self.pointer("CurrentActorRotation"), "<h", 0)
                recover = True
            elif action in range(0x510, 0x513):
                recover = True
        if recover:
            self.emit(RECOVER)
            restart = True
            self.store(
                self.pointer("CurrentActorPosition") + 4,
                "<i",
                self.read(self.s["CurrentWaterBottom"], "<i"),
            )
        elif depth == 2:
            crouch = self.read(self.s["CurrentInput"], "<H") & 0x800
            if action in (0x533, 0x534) and crouch:
                self.action(0x536)
                self.store(self.pointer("CurrentActorRotation"), "<h", 0)
            elif action == 0x534:
                self.action(0x513)
            elif action in (0x530, 0x531, 0x532, 0x533, 0x535, 0x537):
                self.action(0x510)
            elif action not in (
                *range(0x510, 0x516),
                *range(0x520, 0x523),
                0x536,
                0x606,
                0x804,
                0xA16,
            ):
                if actor_state == 5:
                    self.action(0x512)
                    restart = True
                elif actor_state == 2:
                    self.emit(VOICE, actor, 26)
                    self.action(0x536)
                else:
                    position = self.pointer("CurrentActorPosition")
                    velocity = self.pointer("CurrentActorVelocity")
                    for coordinate in (0, 2):
                        self.store(
                            position + coordinate * 4,
                            "<i",
                            signed(
                                self.read(position + coordinate * 4, "<i")
                                + 2 * self.read(velocity + coordinate * 2, "<h")
                            ),
                        )
                    self.action(0x522)
                    if actor == self.pointer("PlayerActor"):
                        self.store(self.s["CameraMode"], "<i", 0)
            self.store(
                self.pointer("CurrentActorPosition") + 4,
                "<i",
                self.read(self.s["CurrentWaterSurface"], "<i"),
            )
            self.store(self.pointer("CurrentActorVelocity") + 2, "<h", 0)
        elif depth == 3 and action not in (*range(0x530, 0x536), 0x537, 0x521, 0xA04):
            self.action(0x530)

        actor = self.pointer("CurrentActor")
        if self.read(actor + 4, "<B") & 0xF0 == 0x10 and self.read(actor + 8, "<h"):
            self.emit(SPLASH, 1)
            self.action(0xB08, 1)
            self.emit(CHANGE, self.request(), 1)
            self.store(self.pointer("CurrentActor") + 8, "<h", 0)
        if self.read(self.pointer("CurrentActorMotion"), "<h") == self.request():
            return 0
        self.emit(DIMENSION, self.read(self.pointer("CurrentActor") + 0x60))
        self.store(
            self.pointer("CurrentActor") + 14,
            "<h",
            short(self.read(DIMENSIONS + 2, "<h") + 200),
        )
        self.emit(CHANGE, self.request(), 1)
        if restart:
            self.store(self.pointer("CurrentActorMotion") + 2, "<h", 0)
        return 1


def check_case(machines, row, changes=None):
    changes = changes or {}
    outcomes = []
    for machine in machines:
        setup(machine, **row)
        s = machine.symbols
        write(machine, ACTOR + 0x34, "<3h", *row.get("velocity", (31, -47, 59)))
        write(
            machine, ACTOR + 0x78, "<h", row.get("motion_action", row.get("action", 0))
        )
        # A second valid actor/motion/context makes callback pointer changes
        # observable without turning them into invalid-memory probes.
        put(machine, OTHER + 0x78, get(machine, ACTOR + 0x78, 28))
        write(machine, OTHER + 4, "<2B", 0x11, 7)
        write(machine, OTHER + 0x34, "<4h", -300, 900, 700, -1234)
        machine.entries.clear()
        indices = Counter()

        def reply(name):
            def invoke(current, args):
                if name == CHANGE and row.get("apply_motion", True):
                    motion = read(current, s["CurrentActorMotion"], "<I")[0]
                    actor = read(current, s["CurrentActor"], "<I")[0]
                    write(current, motion, "<h", short(args[0]))
                    write(current, actor + 5, "<B", args[0] >> 8 & 255)
                elif name == RECOVER:
                    write(
                        current,
                        s["CurrentAction"],
                        "<2h",
                        row.get("recover_action", 0x100),
                        1,
                    )
                index = indices[name]
                indices[name] += 1
                for at, data in changes.get((name, index), ()):
                    put(current, at, data)
                return DIMENSIONS if name == DIMENSION else 0

            return invoke

        machine.leaves.update(
            {name: reply(name) for name in (CHANGE, RECOVER, SPLASH, VOICE, DIMENSION)}
        )
        expected = ExpectedWater(owned(machine), s, row, changes)
        returned = expected.water()
        actual = machine.call(WATER)
        if actual != returned or machine.events != expected.events:
            raise ValueError(
                f"trial water result/calls differ: {row}, {changes}: {(actual, machine.events)} != {(returned, expected.events)}"
            )
        for at, data in expected.memory.items():
            if get(machine, at, len(data)) != data:
                raise ValueError(
                    f"trial water owned memory differs at {at:#x}: {row}, {changes}"
                )
        outcomes.append((state(machine), action_state(machine)))
    same(outcomes, ("water scalar", row, changes))


def check_scalar(machines):
    count = 0
    actions = (
        0,
        3,
        4,
        0x100,
        0x103,
        0x104,
        0x500,
        0x501,
        0x50F,
        *range(0x510, 0x516),
        0x51F,
        *range(0x520, 0x524),
        0x52F,
        *range(0x530, 0x539),
        0x606,
        0x804,
        0xA04,
        0xA16,
        0xB08,
        0xB0A,
        -32768,
    )
    for action, depth, held in itertools.product(
        actions, (-1, 0, 1, 2, 3, 4), (0, 0x800)
    ):
        check_case(machines, dict(action=action, water=depth, held=held, pitch=-32768))
        count += 1
    for kind, health, depth, apply in itertools.product(
        (0, 0x10, 0x11, 0x1F, 0x20, 0x70, 0x75, 0x7F, 0xFF),
        (-32768, -1, 0, 1, 32767),
        (-1, 2, 3),
        (False, True),
    ):
        check_case(
            machines,
            dict(
                kind=kind, health=health, water=depth, action=0x100, apply_motion=apply
            ),
        )
        count += 1
    for kind, action, duration in itertools.product(
        (0, 0x10, 0x70, 0x75), (0x100, 0xB08, 0xB0A), (-32768, -1, 0, 1, 32767)
    ):
        check_case(
            machines,
            dict(kind=kind, health=0, water=2, action=action, duration=duration),
        )
        count += 1
    for actor_state, depth, player, height in itertools.product(
        (0, 2, 5), (0, 1, 2), (False, True), (-32768, -200, 0, 32767)
    ):
        check_case(
            machines,
            dict(
                action=0x100,
                state=actor_state,
                water=depth,
                player=player,
                model_height=height,
                position=(2147483640, -1234, -2147483640),
                velocity=(32767, -32768, -32768),
            ),
        )
        count += 1
    # Matching requested/live actions must suppress the final height/animation
    # update even when depth handling changed the request.
    for action, motion, depth in (
        (3, 0x500, 1),
        (0x104, 0x501, 1),
        (0x100, 0x530, 3),
        (0x510, 0x100, 0),
    ):
        check_case(machines, dict(action=action, motion_action=motion, water=depth))
        count += 1
    return count


def check_mutations(machines, s):
    def word(name, value):
        return s[name], struct.pack("<I", value)

    switched = [
        word("CurrentActor", OTHER),
        word("CurrentActorMotion", OTHER + 0x78),
        word("CurrentActorPosition", OUTPUT + 16),
        word("CurrentActorRotation", RESOURCE + 0x250),
        word("CurrentActorVelocity", OTHER + 0x34),
    ]
    cases = (
        (
            dict(action=0x530, water=1),
            RECOVER,
            switched + [word("CurrentWaterBottom", 0x80000000)],
        ),
        (
            dict(action=0x100, state=2, water=2),
            VOICE,
            switched + [word("CurrentWaterSurface", 0x7FFFFFFF)],
        ),
        (
            dict(action=0x100, kind=0x10, water=3),
            SPLASH,
            switched + [(OTHER + 8, struct.pack("<h", 222))],
        ),
        (dict(action=0x100, kind=0x10, water=3), CHANGE, switched),
        (
            dict(action=3, water=1),
            DIMENSION,
            switched
            + [
                (DIMENSIONS + 2, struct.pack("<h", 32767)),
                (s["CurrentAction"], struct.pack("<h", 0x511)),
            ],
        ),
        (
            dict(action=0x100, health=0, water=3),
            CHANGE,
            switched + [(CLIP + 2, struct.pack("<H", 0x8000))],
        ),
        (
            dict(action=0x100, health=0, water=3),
            SPLASH,
            [
                (ACTOR + 8, struct.pack("<h", 111)),
                (s["CurrentAction"], struct.pack("<h", 0x100)),
            ],
        ),
        (
            dict(action=0x510, water=0),
            CHANGE,
            switched + [(OTHER + 0x7A, struct.pack("<h", 1234))],
        ),
        (
            dict(action=0x530, water=1),
            RECOVER,
            [(s["CurrentAction"], struct.pack("<h", 0x530)), (ACTOR + 4, b"\x10")],
        ),
    )
    for row, entry, writes in cases:
        check_case(machines, row, {(entry, 0): writes})
    return len(cases)


def check_disabled(machines):
    count = 0
    for pointer, mode in itertools.product(
        (0, ACTOR, OTHER, 0xFFFFFFFF), (-2147483648, -1, 0, 1, 2, 2147483647)
    ):
        for machine in machines:
            setup(machine, health=-32768, flags=0xFFFFFFFF)
            machine.leaves.pop(HEALING)
            before = state(machine), owned(machine)
            machine.call(HEALING, pointer, mode)
            assert (state(machine), owned(machine)) == before
        count += 1
    return count


def motion(machine, args):
    write(machine, args[0], "<3h", short(args[1]), 0, 0)
    return 7


def advance(machine, tick, duration=8):
    machine.events.clear()
    frame, loops = read(machine, ACTOR + 0x7A, "<2h")
    if loops != -32768:
        frame += 1
        if frame >= duration:
            frame, loops = 0, short(loops + 1)
        write(machine, ACTOR + 0x7A, "<2h", frame, loops)
    write(machine, machine.symbols["GameTick"], "<i", tick + 1)
    machine.call("UpdatePadHistory", ACTOR + 0xF0, 0)
    put(machine, 0x801FE000, b"\x39" * 0x1000)


def check_swimming(machines):
    for machine in machines:
        setup(
            machine,
            action=0x537,
            flags=0x2000,
            water=3,
            stock=3,
            frame=0,
            duration=8,
            camera=0,
        )
        machine.leaves["UpdateMotion"] = motion
        machine.leaves.pop("GetCommand")
        machine.leaves.pop(HEALING)
        terrain(machine, itertools.repeat((-2345, 0x200)))
        machine.entries.clear()
    for tick in range(64):
        outcomes = []
        for machine in machines:
            advance(machine, tick)
            s = machine.symbols
            depth = (3, 3, 2, 1, 0, 2, 3, 0)[tick // 8]
            write(machine, s["CurrentWaterDepth"], "<i", depth)
            assert machine.call("DispatchCurrentActorState") == 0
            outcomes.append(
                (state(machine), action_state(machine), machine.entries.copy())
            )
            assert read(machine, ACTOR + 0x153, "<B")[0] == 2
            if tick == 3:
                assert machine.entries[HEALING] == 1
                assert machine.entries["RestoreActorBreath"] == 1
                # The trial breath item and its effect both remain disabled.
                # Only the dispatcher has replenished breath (once at tick 3).
                assert read(machine, ACTOR + 7, "<B")[0] == 74
        same(outcomes, ("water/swimming/recovery", tick))
    for machine in machines:
        assert machine.entries[HEALING] == 1
        assert machine.entries[RECOVER] == 2
        assert read(machine, ACTOR + 8, "<h")[0] == 50
        assert read(machine, ACTOR + 0x78, "<h")[0] == 0
    return dict(actor_ticks=64, entries=dict(machines[0].entries))


def check_carried(machines):
    actor_ticks = item_ticks = drops = drawings = 0
    entries = Counter()
    # Three live trial guard kinds drown immediately. A player with no breath
    # reaches the same real death/drop path through periodic health drain.
    for kind, health in ((0x10, 50), (0x11, -1), (0x1F, 32767), (0, 2)):
        for machine in machines:
            setup(
                machine,
                kind=kind,
                health=health,
                player=kind == 0,
                action=0x530 if kind == 0 else 0x100,
                flags=0x2000,
                water=3,
                breath=0,
                frame=0,
                duration=8,
                camera=0,
            )
            machine.leaves["UpdateMotion"] = motion
            machine.leaves.pop("GetCommand")
            machine.leaves.pop(HEALING)
            terrain(machine, itertools.repeat((-2345, 0x200)))
            prepare_pool(machine)
            write(machine, machine.symbols["TrialItemCarriers"], "<4I", *(ACTOR,) * 4)
            machine.entries.clear()
        for tick in range(48):
            outcomes = []
            for machine in machines:
                s = machine.symbols
                advance(machine, tick)
                assert machine.call("DispatchCurrentActorState") == 0
                if tick == 0 and kind:
                    assert machine.entries[DEATH] == 1
                    assert read(machine, ACTOR + 8, "<h")[0] == 0
                    assert read(machine, ACTOR + 0x78, "<h")[0] == 0xB08
                    assert names(machine)[0:2] == [SPLASH, "UpdateMotion"]
                machine.call("UpdateItems")
                outcomes.append(
                    (
                        state(machine),
                        action_state(machine),
                        pool_state(machine),
                        machine.entries.copy(),
                    )
                )
                if machine is machines[0]:
                    drawings += names(machine).count("DrawItem")
                if tick >= 16:
                    assert read(machine, s["TrialItemCarriers"], "<4I") == (0, 0, 0, 0)
                    assert read(machine, ACTOR + 0x7C, "<h")[0] == -32768
            same(outcomes, ("water/death/items", kind, health, tick))
            actor_ticks += 1
            item_ticks += 1
        for machine in machines:
            s = machine.symbols
            assert (
                read(machine, s["ItemFreeCursor"], "<I")[0] == s["ItemFreeSlots"] + 16
            )
            for index, item in enumerate(
                read(machine, s["TrialCarrierItemKinds"], "<4h")
            ):
                assert read(machine, POOL + index * STRIDE, "<2h") == (item, 24)
                assert read(machine, POOL + index * STRIDE + 128, "<I")[0] == ACTOR
        drops += 4
        entries.update(machines[0].entries)
    return dict(
        actor_ticks=actor_ticks,
        item_ticks=item_ticks,
        drops=drops,
        drawings=drawings,
        entries=dict(entries),
    )


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("trial.exe", specs)
    gp = int(specs["trial.exe"]["gp"], 0)
    symbols = bindings()
    sources = independent_sources(symbols)
    machines = [
        WaterMachine(original, symbols, gp),
        WaterMachine(rebuilt, symbols, gp),
        WaterMachine(original, symbols, gp, sources),
    ]
    counts = dict(
        scalar=check_scalar(machines),
        callbacks=check_mutations(machines, symbols),
        disabled=check_disabled(machines),
    )
    print(
        f"Trial water: {sum(counts.values())} cases pass retail/rebuilt/independent C; {counts}; guarded state, calls and returning ABI",
        flush=True,
    )
    print(f"Carried water/swimming/recovery: {check_swimming(machines)}", flush=True)
    print(f"Carried water/death/item dispatch: {check_carried(machines)}")


if __name__ == "__main__":
    main()
