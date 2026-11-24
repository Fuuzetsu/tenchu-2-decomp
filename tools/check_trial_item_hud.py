#!/usr/bin/env python3
"""Check trial item/carrier icons and actual full-HUD state across frames.

Scalar strip cases supply numeric drawing; the carried sequence executes numbers,
notices, inventory search/selection and all mission HUD bodies. Final sprite/quad
submission, sound and the authored archive/TIM replies remain supplied. These are
CPU/source checks, not pixels or ordinary-play evidence.
"""

from collections import Counter
import itertools
import json
import struct

from check_effect_pool import patch, run, word
from check_geometry import ROOT
from check_hud import seed
from check_item_hud import ExpectedItemHud
from check_map_models import owned
from check_map_objects import number
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_engine import bindings
from check_trial_hud import (
    ACTORS,
    HudMachine,
    archive_state,
    compare_call,
    setup as hud_setup,
    sources,
)


def setup(s, initial=None):
    state = hud_setup(s) if initial is None else initial
    old = s["HudAwarenessIcons"] - 8
    contents = state.pop(old)
    first = s["ItemIcons"] - 44
    state.update(
        owned(
            (),
            (
                (first, old + len(contents) - first),
                (s["ItemSelectionRow"] - 8, 20),
                (s["TrialCarrierItemKinds"] - 8, 24),
            ),
        )
    )
    patch(state, old, contents)
    for i in range(22):
        at = s["ItemIcons"] + 36 * i
        half(state, at + 8, 24)
        half(state, at + 10, 24)
        patch(state, at + 20, b"\x80" * 3)
        patch(state, at + 24, struct.pack("<4hi", 12, 12, 4096, 4096, 0))
    for i in range(8):
        patch(state, ACTORS + i * 0x200 + 26, b"\0")
        patch(
            state,
            ACTORS + i * 0x200 + 0x150,
            bytes((i + item + 1) % 255 + 1 for item in range(21)),
        )
    half(state, s["ItemSelectionRow"], 0)
    patch(state, s["ItemNotifications"], struct.pack("<8h", *(-1, 0) * 4))
    patch(state, s["TrialItemCarriers"], bytes(16))
    patch(state, s["TrialCarrierItemKinds"], struct.pack("<4h", 1, 7, 8, 9))
    return state


def strip_state(s, selected, row, inventory, carriers, kinds=(1, 7, 8, 9)):
    state = setup(s)
    for index in range(8):
        actor = ACTORS + index * 0x200
        patch(state, actor + 26, bytes((selected,)))
        patch(
            state,
            actor + 0x150,
            bytes(
                ((item * 37 + 17) % 255 + 1) if inventory & (1 << item) else 0
                for item in range(21)
            ),
        )
    half(state, s["ItemSelectionRow"], row)
    word(state, s["ItemIcons"] + 21 * 36 + 32, -2147483648)
    patch(state, s["ItemNotifications"], struct.pack("<8h", 0, 60, 1, 1, 20, 2, 7, -1))
    patch(state, s["TrialCarrierItemKinds"], struct.pack("<4h", *kinds))
    for index in range(4):
        word(
            state,
            s["TrialItemCarriers"] + index * 4,
            ACTORS if carriers & (1 << index) else ACTORS + 0x200,
        )
    return state


def check_strip(machines, s, state, changes=None):
    seed(machines, state, changes, bounded_items=False)
    for machine in machines:
        machine.bounded_numbers = True
    expected = ExpectedItemHud(state, changes, s)
    expected.items()
    run(machines, state, s["DrawItemHud"], events=expected.events)


def check_strips(machines, s):
    count = 0
    for selected, row, inventory in itertools.product(
        (0, 1, 10, 20, 21, 127, 128, 255),
        (-32768, -1, 0, 1, 4, 5, 20, 21, 32767),
        (0, 1, (1 << 21) - 1, 0x155555, sum(1 << i for i in (1, 7, 13, 14, 18, 20))),
    ):
        check_strip(machines, s, strip_state(s, selected, row, inventory, count % 16))
        count += 1
    for carriers, kinds in itertools.product(
        range(16), ((1, 7, 8, 9), (0, 20, 21, -1), (9, 9, 9, 9), (63, 62, 61, 60))
    ):
        check_strip(machines, s, strip_state(s, 1, 0, (1 << 21) - 1, carriers, kinds))
        count += 1
    for event, writes in (
        (
            ("find", 0),
            [
                (s["PlayerActor"], struct.pack("<I", ACTORS + 0x200)),
                (ACTORS + 0x21A, b"\x14"),
            ],
        ),
        (("number", 0), [(ACTORS + 0x153, b"\0"), (ACTORS + 26, b"\x07")]),
        (
            ("sprite", 0),
            [
                (s["PlayerActor"], struct.pack("<I", ACTORS + 0x400)),
                (ACTORS + 0x553, b"\0"),
            ],
        ),
        (
            ("sprite", 1),
            [
                (s["ItemSelectionRow"], struct.pack("<h", -32768)),
                (s["ItemIcons"] + 21 * 36 + 32, struct.pack("<i", 2147483647)),
            ],
        ),
        (
            ("notifications", 0),
            [
                (s["ItemNotifications"], struct.pack("<8h", 0, 0, 1, 1, 2, 1, 3, 1)),
                (s["TrialCarrierItemKinds"], struct.pack("<4h", 20, 1, 0, 7)),
            ],
        ),
        (
            ("notifications", 0),
            [(s["PlayerActor"], bytes(4)), (s["TrialItemCarriers"], bytes(16))],
        ),
    ):
        check_strip(
            machines, s, strip_state(s, 3, 0, (1 << 21) - 1, 15), {event: writes}
        )
        count += 1
    # Change both the live player and a later carrier's signed icon index after
    # the first carrier submission. Slot zero does not advance the X position.
    baseline = strip_state(s, 3, 0, (1 << 21) - 1, 15)
    scalar = ExpectedItemHud(baseline, symbols=s)
    scalar.items()
    sprites = [event for event in scalar.events if event[0] == "sprite"]
    first = next(
        index
        for index, event in enumerate(sprites)
        if struct.unpack_from("<h", event[3], 6)[0] == 88
    )
    changes = {
        ("sprite", first): [
            (s["PlayerActor"], struct.pack("<I", ACTORS + 0x200)),
            (
                s["TrialItemCarriers"] + 4,
                struct.pack("<3I", ACTORS + 0x200, ACTORS, ACTORS + 0x200),
            ),
            (s["TrialCarrierItemKinds"] + 6, struct.pack("<h", -1)),
        ]
    }
    check_strip(machines, s, strip_state(s, 3, 0, (1 << 21) - 1, 15), changes)
    return count + 1


def check_carried(machines, s):
    state = setup(s, archive_state(s, 9))
    seed(machines, state, bounded_items=False)
    for machine in machines:
        machine.bounded_numbers = False
    calls, frames, entries = 0, 0, Counter()

    def step(name, args=()):
        nonlocal state, calls
        regions, events, invoked = compare_call(machines, state, s[name], args)
        state = {at: bytearray(data) for at, data in regions.items()}
        entries.update(invoked)
        calls += 1
        return events

    step("InitTrialMissionHud")
    step("ShowActorHealth", (ACTORS + 0x200,))
    step("ShowTrialTimeNotice", (2,))
    for item in (0, 1, 7, 8, 9):
        step("NotifyItemPickup", (item,))
    half(state, s["TrialMissionHeaderData"] + 0x206, 18, machines)
    half(state, s["TrialMissionHeaderData"] + 0x20A, 30, machines)
    word(state, s["HudPulse"], 0, machines)
    submitted, frozen = 0, None
    for frame in range(320):
        word(state, s["GameTick"], frame, machines)
        word(state, s["TrialElapsedTicks"], frame * 4, machines)
        half(state, s["TrialRemainingEnemies"], max(0, 14 - frame // 22), machines)
        if frame in (80, 180):
            word(
                state,
                s["PlayerActor"],
                ACTORS + (0x200 if frame == 80 else 0),
                machines,
            )
        player = number(state, s["PlayerActor"], "<I")
        if frame % 23 == 0:
            for index in range(4):
                word(
                    state,
                    s["TrialItemCarriers"] + index * 4,
                    (0, ACTORS, ACTORS + 0x200)[(frame // 23 + index) % 3],
                    machines,
                )
        if frame % 19 == 0:
            step("NotifyItemPickup", ((frame // 19) % 21,))
        if frame % 7 == 0:
            step("SelectActorItem", (player, frame & 1))
        if frame == 120:
            patch(state, player + 26, b"\x80", machines)
        if frame == 125:
            patch(state, player + 26, b"\x07", machines)
            half(state, s["ItemSelectionRow"], 0, machines)
        events = step("DrawTrialMissionHud")
        submitted += sum(event[0] == "sprite" for event in events)
        frames += 1
        if 120 <= frame < 125:
            assert not any(event[0] == "notifications" for event in events)
            notices = bytes(
                state[s["ItemIcons"] - 44][
                    s["ItemNotifications"] - (s["ItemIcons"] - 44) : s[
                        "ItemNotifications"
                    ]
                    - (s["ItemIcons"] - 44)
                    + 16
                ]
            )
            if frozen is None:
                frozen = notices
            assert notices == frozen
        assert number(state, s["HudHealthTimers"], "<i") == max(0, 299 - frame)
        assert number(state, s["HudTrackedActors"], "<I") == (
            ACTORS + 0x200 if frame < 299 else 0
        )
    assert number(state, s["TrialTimeNoticeTicks"], "<i") == 0
    assert entries[s["DrawItemHud"]] == frames
    assert entries[s["DrawPickupNotifications"]] == frames - 5
    for name in (
        "SelectActorItem",
        "CountActorItems",
        "FindActorItem",
        "NotifyItemPickup",
        "DrawHudNumber",
        "DrawTrialClock",
        "DrawTrialMissionTimer",
        "DrawTrialTimeNotice",
    ):
        assert entries[s[name]]
    return calls, frames, submitted, entries[s["DrawHudNumber"]]


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("trial.exe", specs)
    s = bindings()
    machines = [HudMachine(image, s) for image in (original, rebuilt)]
    machines.append(HudMachine(rebuilt, s, sources(s)))
    print(
        f"Trial item HUD: {check_strips(machines, s)} scalar strip/carrier cases pass",
        flush=True,
    )
    calls, frames, sprites, numbers = check_carried(machines, s)
    print(
        f"Trial full HUD: {calls} carried calls / {frames} frames / {sprites} supplied sprite submissions / {numbers} actual numeric calls pass",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
