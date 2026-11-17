#!/usr/bin/env python3
"""Check trial pickup construction, special-item carriers and live dispatch.

The original/rebuilt executable and AI overlay execute alongside all independently
linked exact C. Pool ownership, collision iteration, RNG, motion helpers, inventory,
notifications and alert publication run. Terrain, world attachments, item motion,
model drawing, actor action/selection, sound and explosion are supplied boundaries.
These owned state fixtures are not ordinary-play validation.
"""

import hashlib
import itertools
import json
import re
import struct

import unicorn
from unicorn import mips_const as mips

from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, run, word
from check_geometry import ROOT, signed
from check_graphics import put
import check_item_pool as pool
import check_pickup_control as control
from check_sprite_spawns import half
from check_trial_engine import bindings, independent_sources
from check_trial_surfaces import extend_region

MODULE = "trial/datamng.bin"
SPECIAL = (1, 7, 8, 9)


class PickupMachine(control.PickupMachine):
    def __init__(self, image, module, **kwargs):
        super().__init__(image, **kwargs)
        put(self, 0x800CC2C8, module)
        self.track_drops = False
        self.drop_index, self.drop_changes = 0, {}
        entry = self.redirects.get(
            self.symbols["DropHeldActorItem"], self.symbols["DropHeldActorItem"]
        )
        self.cpu.hook_add(unicorn.UC_HOOK_CODE, self.drop, begin=entry, end=entry)

    def drop(self, cpu, address, size, data):
        if not self.track_drops:
            return
        args = [cpu.reg_read(mips.UC_MIPS_REG_A0 + i) for i in range(3)]
        self.events.append(("drop", args[0], args[1], signed(args[2])))
        for target, contents in self.drop_changes.get(self.drop_index, ()):
            put(self, target, contents)
        self.drop_index += 1


def special_cases(machines, math, symbols):
    count = 0
    for item, position in itertools.product(
        (*SPECIAL, 65537, 65543, 65544, 65545, -65535, -65529, 2147483647, -2147483648),
        (
            pool.POSITION,
            pool.POOL + 20,
            pool.POOL + 40,
            symbols["TrialItemSpawnPositions"],
            symbols["TrialItemSpawnPositions"] + 8,
        ),
    ):
        pool.pickup_case(
            machines,
            math,
            symbols=symbols,
            entry=symbols["PlaceItemPickup"],
            actor=0,
            item=item,
            position=position,
        )
        count += 1
    for item in SPECIAL:
        pool.pickup_case(
            machines,
            math,
            symbols=symbols,
            entry=symbols["PlaceItemPickup"],
            actor=0,
            item=item,
            changes={
                "collision": [(pool.POOL + 40, struct.pack("<4i", 71, -83, 97, -101))]
            },
        )
        count += 1
    for item, y, height in itertools.product(
        (*SPECIAL, 0, 6, 10),
        (4999, 5000, 5001, 2147483647, -2147483648),
        (-2147483648, -1234, 5001),
    ):
        control.case(
            machines,
            math,
            symbols=symbols,
            campaign=False,
            item=item,
            y=y,
            height=height,
            contacts=(),
        )
        count += 1
    for item, actor, player, amount in itertools.product(
        (*SPECIAL, 0, 6, 10, 20),
        (pool.ACTOR, control.ACTOR_B),
        (pool.ACTOR, control.ACTOR_B),
        (0, 255),
    ):
        # The second contact record owns ACTOR_B; the first is an inert obstacle.
        contacts = (0x2000,) if actor == pool.ACTOR else (0, 0x2000)
        control.case(
            machines,
            math,
            symbols=symbols,
            campaign=False,
            item=item,
            contacts=contacts,
            player=player,
            amount=amount,
            stock=255,
        )
        count += 1
    for item in SPECIAL:
        for event, changes in (
            ("action", [(symbols["CurrentActor"], struct.pack("<I", control.ACTOR_B))]),
            ("action", [(pool.POOL, struct.pack("<h", 10))]),
            ("action", [(pool.POOL, struct.pack("<h", 7))]),
            ("notify", [(pool.POOL, struct.pack("<h", 6))]),
            (
                "terrain",
                [
                    (
                        symbols["TrialItemSpawnPositions"],
                        struct.pack("<4i", 11, 22, 33, 44),
                    )
                ],
            ),
        ):
            control.case(
                machines,
                math,
                symbols=symbols,
                campaign=False,
                item=item,
                y=6000,
                changes={event: changes},
            )
            count += 1
    return count


def carrier_drop(machines, expected, actor, changes=None):
    symbols = expected.symbols
    changes = changes or {}
    for machine in machines:
        machine.track_drops = True
        machine.drop_index, machine.drop_changes = 0, changes
        machine.height, machine.attachment = expected.height, expected.attachment
    expected.events.clear()
    calls = 0
    for i in range(4):
        carrier = symbols["TrialItemCarriers"] + i * 4
        if expected.read(carrier, "<I") == actor:
            item = expected.read(symbols["TrialCarrierItemKinds"] + i * 2, "<h")
            expected.emit("drop", actor, 0, item)
            for address, contents in changes.get(calls, ()):
                patch(expected.state, address, contents)
            calls += 1
            expected.pickup(symbols["DropHeldActorItem"], actor, 0, item)
            word(expected.state, carrier, 0)
    run(
        machines,
        expected.state,
        symbols["DropActorTrialItems"],
        (actor,),
        events=expected.events,
    )
    if any(machine.drop_index != calls for machine in machines):
        raise ValueError("trial carrier drop callback count differs")
    for machine in machines:
        machine.track_drops = False
    expected.events.clear()
    return calls


def carrier_cases(machines, math, symbols):
    count = 0
    combinations = [
        (owners, pool.ACTOR, {})
        for owners in itertools.product((0, pool.ACTOR, control.ACTOR_B), repeat=4)
    ]
    combinations += [
        (owners, control.ACTOR_B, {})
        for owners in (
            (pool.ACTOR,) * 4,
            (control.ACTOR_B,) * 4,
            (0, control.ACTOR_B, pool.ACTOR, control.ACTOR_B),
        )
    ]
    for changes in (
        {
            0: [
                (
                    symbols["TrialItemCarriers"],
                    struct.pack("<4I", control.ACTOR_B, pool.ACTOR, pool.ACTOR, 0),
                )
            ]
        },
        {
            0: [
                (
                    symbols["TrialCarrierItemKinds"] + 2,
                    struct.pack("<3h", -32768, 32767, -1),
                )
            ]
        },
        {1: [(symbols["TrialItemCarriers"] + 12, struct.pack("<I", control.ACTOR_B))]},
    ):
        combinations.append(((pool.ACTOR,) * 4, pool.ACTOR, changes))
    for owners, actor, changes in combinations:
        expected = control.case(
            machines,
            math,
            symbols=symbols,
            campaign=False,
            ticks=0,
            carriers=owners,
            contacts=(),
        )
        expected.reset()
        pool.execute(machines, expected, symbols["ResetItems"])
        extend_region(
            machines, expected.state, symbols["TrialCarrierItemKinds"] - 8, 24
        )
        patch(
            expected.state,
            symbols["TrialCarrierItemKinds"],
            struct.pack("<4h", *SPECIAL),
            machines,
        )
        word(expected.state, control.ACTOR_B + 96, pool.MODEL, machines)
        carrier_drop(machines, expected, actor, changes)
        count += 1
    return count


def dispatch_tick(machines, expected):
    symbols = expected.symbols
    expected.events.clear()
    slot = expected.read(symbols["ItemList"] + 4, "<I")
    if slot:
        if slot != pool.POOL or expected.read(slot + 4, "<I"):
            raise ValueError("carried pickup fixture expected one live item")
        handler = expected.read(slot + 2, "<h")
        entry = {
            24: "ControlItemPickup",
            25: "ControlFallingPickup",
            26: "ControlThrownPickup",
        }.get(handler)
        if entry:
            expected.control(symbols[entry], machines[0].motion_result)
        elif handler != 28:
            raise ValueError(f"unexpected carried pickup handler: {handler}")
    word(expected.state, symbols["ItemAimTicks"], 0)
    run(machines, expected.state, symbols["UpdateItems"], events=expected.events)
    expected.events.clear()


def lifecycle(machines, math, symbols):
    operations = 0
    for item in (*SPECIAL, 10):
        expected = control.case(
            machines,
            math,
            symbols=symbols,
            campaign=False,
            ticks=0,
            carriers=(0,) * 4,
            item=item,
            contacts=(),
        )
        for name, size in (
            ("TrialCarrierItemKinds", 8),
            ("HeldItemModel", 4),
            ("CameraMode", 4),
            ("ItemAimTicks", 4),
        ):
            extend_region(machines, expected.state, symbols[name] - 8, size + 16)
        patch(
            expected.state,
            symbols["TrialCarrierItemKinds"],
            struct.pack("<4h", *SPECIAL),
            machines,
        )
        word(expected.state, symbols["HeldItemModel"], 0, machines)
        word(expected.state, symbols["CameraMode"], 0, machines)
        expected.reset()
        pool.execute(machines, expected, symbols["ResetItems"])
        half(expected.state, symbols["ActorCollisionCount"], 8, machines)
        patch(
            expected.state,
            pool.POSITION,
            struct.pack("<4i", 100, 1000, -300, 37),
            machines,
        )
        result = expected.pickup(symbols["PlaceItemPickup"], 0, pool.POSITION, item)
        pool.execute(
            machines,
            expected,
            symbols["PlaceItemPickup"],
            (pool.POSITION, item),
            result,
        )
        operations += 2

        def contacts(present):
            slot = expected.read(pool.POOL + 102, "<h")
            record = symbols["ActorCollisions"] + slot * 48
            word(expected.state, record + 16, int(present), machines)
            patch(
                expected.state, record + 40, struct.pack("<Q", int(present)), machines
            )
            half(expected.state, symbols["ActorCollisions"] + 26, 0x2000, machines)
            word(expected.state, symbols["ActorCollisions"] + 36, pool.ACTOR, machines)

        contacts(True)
        dispatch_tick(machines, expected)
        operations += 1
        if expected.read(symbols["ItemList"] + 4, "<I"):
            raise ValueError("trial pickup remained linked after collection")
        if item in SPECIAL:
            carrier_drop(machines, expected, pool.ACTOR)
        else:
            result = expected.pickup(symbols["DropHeldActorItem"], pool.ACTOR, 0, item)
            for machine in machines:
                machine.height, machine.attachment = (
                    expected.height,
                    expected.attachment,
                )
            pool.execute(
                machines,
                expected,
                symbols["DropHeldActorItem"],
                (pool.ACTOR, 0, item),
                result,
            )
        operations += 1
        contacts(False)
        for result in (0, 0, 1):
            for machine in machines:
                machine.motion_result = result
            dispatch_tick(machines, expected)
            operations += 1
        # Let the actual falling handler settle; the motion boundary above only
        # supplies flight outcomes, while the scalar 180-unit floor steps execute.
        for _ in range(16):
            dispatch_tick(machines, expected)
            operations += 1
            if (
                expected.read(pool.POOL + 2, "<h") == 24
                and expected.read(pool.POOL + 44) == expected.height
            ):
                break
        else:
            raise ValueError("dropped pickup did not settle through the dispatcher")
        contacts(True)
        dispatch_tick(machines, expected)
        operations += 1
        for _ in range(2):
            dispatch_tick(machines, expected)
            operations += 1
        if expected.read(symbols["ItemList"] + 4, "<I"):
            raise ValueError("recollected trial pickup leaked an item")
    # Slot 28 is a persistent empty callback, established by the original table.
    expected = control.case(
        machines, math, symbols=symbols, campaign=False, ticks=0, contacts=()
    )
    for name in ("HeldItemModel", "CameraMode", "ItemAimTicks"):
        extend_region(machines, expected.state, symbols[name] - 8, 20)
        word(expected.state, symbols[name], 0, machines)
    half(expected.state, pool.POOL + 2, 28, machines)
    for _ in range(3):
        dispatch_tick(machines, expected)
        operations += 1
    return operations


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    images = {}
    for target in ("trial.exe", MODULE):
        original = (ROOT / specs[target]["path"]).read_bytes()
        rebuilt = (ROOT / ".build" / target / "image.bin").read_bytes()
        if (
            hashlib.sha256(original).hexdigest() != specs[target]["sha256"]
            or rebuilt != original
        ):
            raise ValueError(f"run the exact {target} build before trial pickup checks")
        images[target] = original, rebuilt
    symbols = bindings()
    for name, value in re.findall(
        r"PROVIDE\((\w+) = (0x[0-9a-f]+)\);",
        (ROOT / "config/trial_datamng.bin.symbols.ld").read_text(),
    ):
        value = int(value, 16)
        if symbols.setdefault(name, value) != value:
            raise ValueError(f"conflicting trial/module binding: {name}")
    symbols.update(RandomSeed=0x800CBE38)
    sources = independent_sources(symbols)
    start = (max(at + len(code) for at, code, _ in sources) + 15) & ~15
    sources += independent_sources(symbols, MODULE, start_address=start)
    gp = int(specs["trial.exe"]["gp"], 0)
    for index, name in (
        (24, "ControlItemPickup"),
        (25, "ControlFallingPickup"),
        (26, "ControlThrownPickup"),
        (28, "ControlNoopItem"),
    ):
        at = symbols["ItemHandlers"] - 0x80011800 + index * 4
        if struct.unpack_from("<I", images["trial.exe"][0], at)[0] != symbols[name]:
            raise ValueError(f"trial handler {index} no longer names {name}")
    machines = [
        PickupMachine(images["trial.exe"][i], images[MODULE][i], symbols=symbols, gp=gp)
        for i in range(2)
    ]
    machines.append(
        PickupMachine(
            images["trial.exe"][0],
            images[MODULE][0],
            symbols=symbols,
            gp=gp,
            sources=sources,
        )
    )
    math = ThinkingMachine(
        images["trial.exe"][0], gp=gp, sqrt_address=symbols["SquareRoot0"]
    )
    counts = {
        "construction": pool.pickup_cases(machines, math, symbols),
        "construction lifetimes": pool.pickup_lifecycle(machines, math, symbols),
    }
    print(f"Trial pickup construction: {counts}", flush=True)
    counts["control"] = control.checks(machines, math, symbols, campaign=False)
    counts["selection refresh"] = control.refresh_checks(machines, math, symbols)
    print(f"Trial pickup control: {counts}", flush=True)
    counts["special items"] = special_cases(machines, math, symbols)
    counts["carrier drops"] = carrier_cases(machines, math, symbols)
    counts["carried dispatch"] = lifecycle(machines, math, symbols)
    print(
        f"Trial pickups: {sum(counts.values())} original/rebuilt/independent cases/operations pass with {len(sources)} executable/module source units: {counts}"
    )


if __name__ == "__main__":
    main()
