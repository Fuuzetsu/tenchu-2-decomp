#!/usr/bin/env python3
"""Check the complete JP campaign tables with their actual C consumers.

Routing executes with phase/pack/handoff replies supplied. Mission objectives
execute with the existing resource, actor and presentation boundaries supplied.
These authored CPU fixtures establish source-data fidelity, not ordinary play.
"""

import hashlib
import itertools
import json
import struct

from build import compile_fixture
import check_campaign as campaign
from check_effect_pool import patch, verify, word
from check_geometry import ROOT
from check_graphics import get
import check_mission as mission
from check_sprite_spawns import half
from check_trial_surfaces import extend_region

RELOCATED = 0x801A9000
RECORD_BYTES, TABLE_BYTES = 259 * 16, 259 * 16 + 3 * 11 * 2


def source_image(body, gp, payload, rodata=None):
    wrapper = ROOT / f".build/fixtures/campaign_table_{body}.c"
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    wrapper.write_text(
        '#include "../../src/game.exe/campaign_data.c"\n'
        f'#include "../../src/game.exe/{body}.c"\n'
    )
    code = compile_fixture(
        wrapper,
        campaign.CODE,
        gp,
        rodata_address=rodata,
        data_address=RELOCATED,
    )
    if code[RELOCATED - campaign.CODE :] != payload:
        raise ValueError(f"independently linked {body} tables differ")
    return code


def install_tables(state, table, payload):
    # The source run must use its new table address. Surviving retail data must
    # not let an accidentally unrelocated reference pass this check.
    patch(state, campaign.TABLE, b"\xff" * TABLE_BYTES)
    if table != campaign.TABLE:
        extend_region((), state, table - 8, TABLE_BYTES + 16)
    patch(state, table, payload)


def gameplay_state(state):
    # Each complete table region and its guards are checked separately. Only
    # their addresses differ between the original and independently linked C.
    return tuple(
        (address, bytes(contents))
        for address, contents in sorted(state.items())
        if address not in (campaign.TABLE - 64, RELOCATED - 8)
    )


def compare(outputs, label):
    if any(output != outputs[0] for output in outputs[1:]):
        raise ValueError(f"retail/rebuilt/relocated campaign state differs: {label}")


def route(group, original, payload, sequence, hero, selected=0, enabled=0, **config):
    machine, table = group
    state = campaign.setup(original, sequence, hero, selected, enabled)
    install_tables(state, table, payload)
    machine.configure(**config)
    for address, contents in state.items():
        campaign.put(machine, address, bytes(contents))
    expected = campaign.ExpectedCampaign(
        state, table=table, starts=table + RECORD_BYTES, sequence_limit=512
    )
    expected.configure(**config)
    wanted = campaign.outcome(expected.run)
    actual = campaign.outcome(lambda: machine.checked_call(campaign.RUN))
    if actual != wanted or machine.events != expected.events:
        raise ValueError(
            f"campaign table routing differs at {sequence}/{hero}: {actual}, {wanted}"
        )
    verify([machine], state)
    return wanted, tuple(machine.events), gameplay_state(state)


def transition_checks(groups, original, payload):
    count = 0
    for sequence, hero, status, enabled in itertools.product(
        range(259), range(3), (-3, -1, 0, 1), (0, 1)
    ):
        outputs = [
            route(
                group,
                original,
                payload,
                sequence,
                hero,
                enabled=enabled,
                default=status,
                stops=(("pack", 1),),
            )
            for group in groups
        ]
        compare(outputs, (sequence, hero, status, enabled))
        count += 1
    return count


def full_routes(groups, original, payload):
    starts = struct.unpack_from("<33h", payload, RECORD_BYTES)
    count = steps = events = 0
    for hero, selected, skip, retry, enabled in itertools.product(
        range(3), range(11), (0, 1), (0, 1), (0, 1)
    ):
        sequence = starts[hero * 11 + selected]
        if sequence < 0:
            continue
        # A failed first gameplay phase follows its actual failure link (or the
        # direct failure screen), then retries once before continuing to the end.
        results = {"event": [skip] * 512}
        if retry:
            results.update(mission=[-1], failure=[-1])
        outputs = [
            route(
                group,
                original,
                payload,
                sequence,
                hero,
                selected,
                enabled,
                results=results,
            )
            for group in groups
        ]
        compare(outputs, ("full", hero, selected, skip, retry, enabled))
        outcome, trace, _ = outputs[0]
        if outcome != ("return", -2):
            raise ValueError(f"campaign route did not reach its ending: {outcome}")
        steps += sum(event[0] == "pack" for event in trace)
        events += len(trace)
        count += 1
    return count, steps, events


def objective_state(original, payload, table, index, row, complete):
    kind, map_id, _, _, x, y, z, radius = row
    objective = kind & 15
    hero = 0 if index < 101 else 1 if index < 185 else 2
    state = mission.setup(original, hero, map_id, objective)
    install_tables(state, table, payload)
    half(state, campaign.CURRENT, index)
    # Own four actors so multi-target record 147 must find all three kinds.
    half(state, mission.COUNT, 4)
    for i in range(1, 4):
        actor = mission.A + i * 0x200
        word(state, mission.ACTORS + i * 4, actor)
        patch(state, actor, bytes(0x200))
        word(state, actor, 0x10)
        actor_kind = row[3 + i] if objective in (3, 4) and row[3 + i] else 0x23
        patch(state, actor + 4, bytes([actor_kind]))
        health = 100
        if objective == 3 and i == 1:
            health = 49 if complete else 50
        if objective == 4:
            health = 0 if complete or i != 1 else 1
        half(state, actor + 8, health)
        half(state, actor + 10, 100)
        word(state, actor + 0x2C, actor + 0x170)
        word(state, actor + 0x30, actor + 0x180)
    if objective in (1, 2):
        patch(
            state,
            mission.A + 0x170,
            struct.pack(
                "<3i", (x if complete else x + radius + 1) * 1000, y * 1000, z * 1000
            ),
        )
    if objective == 5:
        patch(state, mission.STATS + 5, bytes([x if complete else x - 1]))
    if objective == 6:
        patch(state, mission.STATS + 5, bytes([3 if complete else 2]))
    return state


def objective_checks(groups, original, payload):
    count = events = 0
    records = list(struct.iter_unpack("<3H5h", payload[:RECORD_BYTES]))
    for index, row in enumerate(records):
        if row[0] & 0xF0 != 0x30:
            continue
        objective = row[0] & 15
        # Pending probes stop before the second frame's condition evaluation;
        # successful probes run the full completion countdown and cleanup.
        for complete in (False, True):
            outputs = []
            for machine, table in groups:
                state = objective_state(original, payload, table, index, row, complete)
                machine.configure(state, stops=() if complete else (("collisions", 1),))
                result = mission.execute(machine)
                expected = (
                    ("return", {1: 1, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5}[objective])
                    if complete
                    else ("stop", ("collisions", 1))
                )
                if result != expected:
                    raise ValueError(f"sequence {index} objective {complete}: {result}")
                outcome = expected[1] if complete else 0
                if get(machine, mission.STATS, 2) != bytes((objective, outcome)):
                    raise ValueError("mission objective/outcome publication differs")
                targets = [mission.A, 0, 0]
                if objective in (3, 4):
                    for i, kind in enumerate(row[4:7]):
                        if kind:
                            targets[i] = mission.A + (i + 1) * 0x200
                if get(machine, mission.TARGETS, 12) != struct.pack("<3I", *targets):
                    raise ValueError("campaign objective selected the wrong actors")
                # The routed source data is immutable, including unused records,
                # the original poisoned location and both sets of table guards.
                for address in (campaign.TABLE - 64, RELOCATED - 8):
                    if (
                        address in state
                        and get(machine, address, len(state[address])) != state[address]
                    ):
                        raise ValueError("mission changed campaign table bytes/guards")
                memory = {
                    address: get(machine, address, len(contents))
                    for address, contents in state.items()
                }
                outputs.append((result, tuple(machine.events), gameplay_state(memory)))
            compare(outputs, ("objective", index, complete))
            events += len(outputs[0][1])
            count += 1
    return count, events


def main():
    spec = json.loads((ROOT / "config/images.json").read_text())["game.exe"]
    original = (ROOT / spec["path"]).read_bytes()
    rebuilt = (ROOT / ".build/game.exe/image.bin").read_bytes()
    if hashlib.sha256(original).hexdigest() != spec["sha256"] or rebuilt != original:
        raise ValueError("run the exact GAME.EXE build before campaign table checks")
    offset = campaign.TABLE - 0x80011800
    payload = original[offset : offset + TABLE_BYTES]
    code = source_image("campaign", campaign.GP, payload)
    groups = [
        (campaign.CampaignMachine(original), campaign.TABLE),
        (campaign.CampaignMachine(rebuilt), campaign.TABLE),
        (campaign.CampaignMachine(rebuilt, code), RELOCATED),
    ]
    count = transition_checks(groups, original, payload)
    print(f"Campaign tables: {count} transitions / all 259 rows pass", flush=True)
    count, steps, events = full_routes(groups, original, payload)
    print(
        f"Campaign tables: {count} full routing checks / {steps} phases / "
        f"{events} ordered events pass; phase handlers supplied",
        flush=True,
    )
    code = source_image("mission", mission.GP, payload, mission.RODATA)
    groups = [
        (mission.MissionMachine(original), campaign.TABLE),
        (mission.MissionMachine(rebuilt), campaign.TABLE),
        (mission.MissionMachine(rebuilt, code), RELOCATED),
    ]
    count, events = objective_checks(groups, original, payload)
    print(
        f"Campaign tables: {count} mission objective checks / {events} events pass "
        "retail/rebuilt/relocated C; resource/actor/display boundaries supplied",
        flush=True,
    )


if __name__ == "__main__":
    main()
