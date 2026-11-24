#!/usr/bin/env python3
"""Check generated trial collision nodes, cell ordering and map lifetimes.

New bodies use scalar state/order oracles. Existing heap and object-placement
components execute with owned layouts/models. Queries consume the published map;
this is CPU collision evidence, not rendered output or ordinary play.
"""

from collections import Counter
import itertools
import json
import random
import struct

from build import compile_fixture
from check_actor_thinking import ThinkingMachine
from check_effect_pool import patch, verify, word
from check_geometry import ROOT, short
from check_graphics import get, put
from check_sprite_spawns import half
from check_trial_camera import verified_images
from check_trial_engine import bindings, independent_sources
from check_water_effects import peek
import check_trial_map_loading as loading
import check_trial_map_terrain as terrain

NODES, CELL, ALTERNATE = loading.NODES, 0x80150008, 0x80158008
NAMES = {
    **terrain.NAMES,
    "CountTrialTerrainNodes": "capacity",
    "BuildTrialTerrainNodes": "nodes",
    "InitTrialMapObjects": "objects",
    "PublishTrialCollisionMap": "publish",
    "InitTrialTerrainCell": "cell",
}


def payload(name, args, read):
    if name == "capacity":
        return (name,)
    if name == "nodes":
        return (name, args[0] & 0xFFFFFFFF, short(args[1]), short(args[2]))
    if name in ("objects", "publish", "cell"):
        count = args[2] if name == "cell" else args[1]
        node = args[0] & 0xFFFFFFFF
        prefix = (
            (name, node, args[1] & 0xFFFFFFFF, count)
            if name == "cell"
            else (name, node, count)
        )
        return (*prefix, read(node, max(0, count) * 16))
    return terrain.payload(name, args, read)


class CollisionMachine(loading.LoadingMachine):
    event_payload = staticmethod(payload)

    def __init__(self, image, s, gp, sources=()):
        super().__init__(image, s, gp, sources, names=NAMES, supplied=set())

    def call(self, entry, *args, instruction_limit=20000000):
        return super().call(entry, *args, instruction_limit=instruction_limit)


def own(state, at, size):
    """Extend overlapping owned spans without losing their existing contents."""
    first, last = at, at + size
    spans = []
    for base, data in state.items():
        if base < last and base + len(data) > first:
            spans.append((base, data))
            first, last = min(first, base), max(last, base + len(data))
    merged = bytearray(b"\x69" * (last - first))
    for base, data in spans:
        merged[base - first : base - first + len(data)] = data
        del state[base]
    state[first] = merged


def initial_state(s):
    state = terrain.initial_state(s, heap=True)
    for at, size in (
        (CELL - 8, 48),
        (ALTERNATE - 8, 288),
        (s["TrialCollisionMap"] - 8, 288),
        (s["TrialTerrainBuildScratch"] - 8, 20),
    ):
        own(state, at, size)
    for name in (
        "CurrentTerrain",
        "TerrainCurrentNode",
        "TerrainLastNode",
        "TerrainNodeIndex",
        "TerrainMaterial",
    ):
        own(state, s[name] - 8, 20)
        word(state, s[name], 0)
    word(state, s["TrialTerrainBuildScratch"], 0)
    return state


class Expected(terrain.Expected):
    event_payload = staticmethod(payload)

    def install(self):
        self.events.clear()
        self.occurrences.clear()
        super().install()

    def count_nodes(self):
        self.emit("capacity")
        count = 0
        for i in range(1024):
            at = self.s["TrialMapLayout"] + i * 12
            action = self.value(at + 6, "<H")
            count += 3 if action & 0x30 else 2 if action & 0x88 else 1
            model = self.value(at + 2, "<B")
            if model != 63:
                flags = self.value(self.s["TrialObjectDefinitions"] + model * 4)
                count += bool(
                    (flags & 15 and flags != 3) or flags & 0xF000 in (0x1000, 0x2000)
                )
        return count

    def nodes(self, output, column, row):
        self.emit("nodes", output, column, row)
        column, row = short(short(column) * 8), short(short(row) * 8)
        count = 0
        for j in range(8):
            for i in range(8):
                cell = self.cell(row + j, column + i)
                x, z = (column + i - 16) * 200, (16 - row - j) * 200

                def value(offset, fmt="<H"):
                    return self.value(cell + offset, fmt)

                def bounds():
                    for offset, v in ((4, x), (6, z - 200), (8, x + 200), (10, z)):
                        half(self.state, output + offset, v)

                def finish():
                    nonlocal output, count
                    half(self.state, output + 14, -1)
                    output += 16
                    count += 1

                def flat(y, flags):
                    half(self.state, output + 2, 0)
                    half(self.state, output, y)
                    bounds()
                    half(self.state, output + 12, flags)
                    finish()

                def object_top():
                    kind = 0
                    model = value(2, "<B")
                    definition = self.s["TrialObjectDefinitions"] + model * 4
                    flags = self.value(definition, "<H")
                    if model != 63 and flags & 0xF0 != 0x50 and flags & 15:
                        kind = flags & 15
                        height = (value(4) >> 8) * 100 + self.value(
                            definition + 2, "<B"
                        ) * 10
                        if height <= 600:
                            flat(-height, 0)
                    return kind

                def action_object():
                    model = value(2, "<B")
                    return model != 63 and self.value(
                        self.s["TrialObjectDefinitions"] + model * 4, "<H"
                    ) & 0xF000 in (0x1000, 0x2000)

                action = value(6)
                if action & 6:
                    rotation = value(1, "<B")
                    scale = 1 if action & 2 else 2
                    half(
                        self.state, output + 2, scale * (-100 if rotation < 2 else 100)
                    )
                    y = value(4) >> 8
                    if rotation < 2:
                        y -= 1 if value(6) & 2 else 2
                    half(self.state, output, -y * 100)
                    half(
                        self.state,
                        output + 12,
                        0xC000 if rotation in (0, 2) else 0x8000,
                    )
                    bounds()
                    finish()
                elif action & 0x488:
                    if short(action) != 0x400:
                        flat(0, 0x200)
                    elif action_object():
                        flat(0, 0x400)
                    half(self.state, output + 2, 0)
                    half(self.state, output, value(4, "<B") * 100)
                    bounds()
                    if self.value(cell + 6) == 8:
                        half(self.state, output + 12, 0x300)
                    elif self.value(cell + 6) == 0x400:
                        half(self.state, output + 12, 0)
                    else:
                        half(self.state, output, 1500)
                        half(self.state, output + 12, 0x400)
                    finish()
                elif action & 0x30:
                    kind = object_top()
                    if -(value(4) >> 8) * 100 >= -599 and kind != 3:
                        flat(-(value(4) >> 8) * 100, 0)
                    flat(0, 0x100)
                    half(self.state, output + 2, 0)
                    half(self.state, output, value(4, "<B") * 100)
                    bounds()
                    half(
                        self.state,
                        output + 12,
                        0x300 if self.value(cell + 6) == 0x10 else 0,
                    )
                    finish()
                elif action & 0x40:
                    if action_object():
                        flat(0, 0x400)
                    flat(3000, 0x400)
                elif value(4) >> 8 < 6:
                    kind = object_top()
                    if kind != 3:
                        flat(-(value(4) >> 8) * 100, 0)
        return count

    def terrain_cell(self, nodes, cell, count):
        self.emit("cell", nodes, cell, count)
        half(self.state, cell, 700)
        word(self.state, cell + 12, nodes)
        half(self.state, cell + 4, count)
        half(self.state, cell + 2, -400)
        for offset in (10, 8, 6):
            half(self.state, cell + offset, 0)
        for i in range(max(0, count)):
            node = nodes + i * 16
            if self.value(cell) > self.value(node):
                half(self.state, cell, self.value(node))
            if self.value(cell + 2) < self.value(node):
                half(self.state, cell + 2, self.value(node))
        height = self.value(cell)
        iterations = 0
        while height <= self.value(cell + 2):
            matching = [
                nodes + i * 16
                for i in range(max(0, count))
                if self.value(nodes + i * 16) == height
            ]
            if len(matching) > 64:
                raise ValueError("fixture exceeds the retail 64-pointer local buffer")
            for i, source in enumerate(matching):
                target = nodes + i * 16
                temporary = peek(self.state, target, 16)
                patch(self.state, target, peek(self.state, source, 16))
                patch(self.state, source, temporary)
            nodes += len(matching) * 16
            count -= len(matching)
            height = short(height + 50)
            iterations += 1
            if iterations > 1400:
                raise ValueError(
                    "fixture would wrap the retail height scan indefinitely"
                )
        if self.value(cell) != self.value(cell + 2):
            height = self.value(cell)
            for bucket in range(3):
                height = short(
                    height
                    + terrain.truncdiv(self.value(cell + 2) - self.value(cell), 4)
                )
                for i in range(max(0, self.value(cell + 4))):
                    if self.value(self.value(cell + 12, "<I") + i * 16) >= height:
                        half(self.state, cell + 6 + bucket * 2, i)
                        break

    def publish(self, nodes, count):
        self.emit("publish", nodes, count)
        s, state = self.s, self.state
        self.clear(s["TrialCollisionMap"], 272)
        patch(
            state,
            s["TrialCollisionMap"],
            struct.pack("<I6h", 0, -3200, -3200, 4, 4, 1600, 16),
        )
        word(state, s["CurrentTerrain"], s["TrialCollisionMap"])
        for z in range(32, -32, -16):
            for x in range(-32, 32, 16):
                used = 0
                while used < count:
                    node = nodes + used * 16
                    if (
                        self.value(node + 4) < x * 100
                        or self.value(node + 6) > z * 100
                        or self.value(node + 8) > (x + 16) * 100
                        or self.value(node + 10) < (z - 16) * 100
                    ):
                        break
                    used += 1
                current = self.value(s["CurrentTerrain"], "<I")
                index = ((z + 32) // 16 - 1) * self.value(current + 8) + (x + 32) // 16
                self.terrain_cell(nodes, current + 16 + index * 16, used)
                nodes += used * 16
                count -= used

    def build(self):
        count = self.count_nodes()
        output = self.memory("allocate", count * 16)
        word(self.state, self.s["TrialTerrainBuildScratch"], output)
        self.clear(output, count * 16)
        output = self.value(self.s["TrialTerrainBuildScratch"], "<I")
        for row in range(4):
            for column in range(4):
                output += self.nodes(output, column, row) * 16
        nodes = self.value(self.s["TrialTerrainBuildScratch"], "<I")
        self.emit("objects", nodes, count)
        self.initialize(nodes, count)
        self.publish(self.value(self.s["TrialTerrainBuildScratch"], "<I"), count)


def node_checks(machines, component, s):
    count = 0
    for action, flags in itertools.product(
        (
            0,
            1,
            2,
            4,
            6,
            8,
            0x10,
            0x20,
            0x30,
            0x40,
            0x80,
            0x400,
            0x488,
            0x4FF,
            0x8010,
            0xFFFF,
        ),
        (0, 3, 0x11, 0x51, 0x1000, 0x2000, 0x9001, 0xFFFF),
    ):
        state = initial_state(s)
        half(state, s["TrialObjectDefinitions"], flags)
        patch(state, s["TrialObjectDefinitions"] + 2, bytes([count % 256]))
        origin = ((0, 0), (1, 2), (3, 3), (0x2001, 0x2001), (-1, 1))[count % 5]
        column, row = (short(v * 8) for v in origin)
        for j, i in itertools.product(range(8), repeat=2):
            at = s["TrialMapLayout"] + ((row + j) * 32 + column + i) * 12
            patch(
                state,
                at + 1,
                bytes([(0, 1, 2, 3, 255)[(i + j) % 5], 63 if (i + j) % 3 == 0 else 0]),
            )
            half(
                state,
                at + 4,
                ((0, 1, 3, 5, 6, 255)[(i + j) % 6] << 8) | (0, 6, 255)[i % 3],
            )
            half(state, at + 6, action)
        oracle = Expected(machines, component, s, state)
        oracle.install()
        capacity = oracle.count_nodes()
        oracle.check("CountTrialTerrainNodes", (), capacity)
        output = NODES + (2 if count & 1 else 0)
        oracle.install()
        emitted = oracle.nodes(output, *origin)
        try:
            oracle.check("BuildTrialTerrainNodes", (output, *origin), emitted)
        except ValueError as error:
            raise ValueError(f"node case {count}: {action:#x}, {flags:#x}") from error
        count += 1
    return count


def cell_checks(machines, component, s):
    cases = [([], count) for count in (-32768, -1, 0)]
    cases += [
        (heights, len(heights))
        for heights in (
            [0],
            [-500],
            [900],
            [100, -100, 0, -100, 150],
            [11, 100, 61, -1, 49],
            [0] * 64,
            list(range(-800, 800, 50)),
            [30000, -32768, -400, 700],
            [700, -400, -401, 701],
        )
    ]
    rng = random.Random(0x2E0C0)
    for _ in range(60):
        heights = [
            rng.randrange(-20, 21) * rng.choice((10, 50))
            for _ in range(rng.randrange(1, 65))
        ]
        cases.append((heights, len(heights)))
    for index, (heights, count) in enumerate(cases):
        state = initial_state(s)
        nodes, cell = NODES + (2 if index & 1 else 0), CELL
        for i, height in enumerate(heights):
            patch(
                state,
                nodes + i * 16,
                struct.pack(
                    "<8h", height, i - 100, -300, 200, 300, 400, short(i * 997), -1
                ),
            )
        oracle = Expected(machines, component, s, state)
        oracle.install()
        oracle.terrain_cell(nodes, cell, count)
        oracle.check("InitTrialTerrainCell", (nodes, cell, count))
    return len(cases)


def publish_checks(machines, component, s):
    for case in range(8):
        state = initial_state(s)
        cursor = NODES
        for row, column in itertools.product(range(4), repeat=2):
            for layer in range(1 + (row + column + case) % 4):
                x, z = column * 1600 - 3200, 3200 - row * 1600
                patch(
                    state,
                    cursor,
                    struct.pack(
                        "<8h", (3 - layer) * 50, 0, x, z - 1600, x + 1600, z, layer, -1
                    ),
                )
                cursor += 16
        count = (cursor - NODES) // 16
        if case in (0, 1):
            count = case - 1
        elif case == 2:
            half(state, NODES + 4, -3201)
        elif case == 3:
            half(state, NODES + 8, -1599)
        oracle = Expected(machines, component, s, state)
        if case == 7:
            patch(
                state, ALTERNATE, struct.pack("<I6h", 0, -3200, -3200, 4, 4, 1600, 16)
            )
            oracle.mutations = {
                ("cell", 0): [
                    (s["CurrentTerrain"], struct.pack("<I", ALTERNATE)),
                    (NODES, struct.pack("<h", -50)),
                ]
            }
        oracle.install()
        oracle.publish(NODES, count)
        oracle.check("PublishTrialCollisionMap", (NODES, count))
    return 8


def query_checks(machines, s, state):
    """Consume published cells in uncached mode; independently scan the node list."""
    checks = 0
    observed_state = {at: bytearray(data) for at, data in state.items()}
    cache_names = (
        "TerrainCurrentNode",
        "TerrainLastNode",
        "TerrainNodeIndex",
        "TerrainMaterial",
    )
    for row, column in itertools.product((0, 7, 8, 15, 16, 23, 24, 31), repeat=2):
        x, z, level = (column - 16) * 200 + 100, (16 - row) * 200 - 100, -1000
        current = struct.unpack("<I", peek(state, s["CurrentTerrain"], 4))[0]
        index = ((z + 3200) // 1600) * 4 + (x + 3200) // 1600
        cell = current + 16 + index * 16
        records = struct.unpack("<h", peek(state, cell + 4, 2))[0]
        start = struct.unpack("<I", peek(state, cell + 12, 4))[0]
        expected = -0x80000000
        current_node, last_node, node_index, material = 0, 0, 0, 0
        for i in range(max(0, records)):
            y, dy, x1, z1, x2, z2, flags, division = struct.unpack(
                "<8h", peek(state, start + i * 16, 16)
            )
            if not (x1 <= x < x2 and z1 <= z < z2) or level > y + max(0, dy):
                continue
            bit = (z - z1) * 4 // (z2 - z1) * 4 + (x - x1) * 4 // (x2 - x1)
            slope = flags & 0xC000
            if (division >> bit) & 1:
                height = y
                if slope == 0x8000:
                    height += terrain.truncdiv((x - x1) * dy, x2 - x1)
                elif slope == 0xC000:
                    height += terrain.truncdiv((z - z1) * dy, z2 - z1)
                if level <= height:
                    expected = -0x80000000 if flags & 0xF00 == 0x100 else height * 10
                    last_node, node_index, material = start + i * 16, i, flags & 65535
                    current_node = 0 if expected == -0x80000000 else last_node
                    break
            elif not slope:
                break
        for machine in machines:
            for name in cache_names:
                put(machine, s[name], b"\0" * 4)
            result = machine.checked_call(
                s["GetTerrainHeight"], x * 10, level * 10, z * 10, 2
            )
            if result != expected:
                raise ValueError(
                    f"generated collision query differs at {row}, {column}: {result} != {expected}"
                )
            for name, value in zip(
                cache_names, (current_node, last_node, node_index, material)
            ):
                word(observed_state, s[name], value)
                if get(machine, s[name], 4) != struct.pack("<I", value):
                    raise ValueError(f"generated query cache differs: {name}")
        checks += 1
    verify(machines, observed_state)
    # Restore only the checked transient caches before continuing cleanup.
    for machine in machines:
        for name in cache_names:
            put(machine, s[name], peek(state, s[name], 4))
    return checks


def set_cell(state, s, row, column, *, high=0, low=6, **kwargs):
    loading.set_cell(state, s, row, column, height=high, **kwargs)
    half(state, s["TrialMapLayout"] + (row * 32 + column) * 12 + 4, high << 8 | low)


def lifetime_checks(machines, component, s):
    counts = Counter()
    flags = (1, 2, 3, 4, 0x1000, 0x2000, 0x3000, 0x9011, 0x21, 0x51, 0x60, 0)
    for scenario in range(3):
        state = initial_state(s)
        for i, flag in enumerate(flags):
            patch(
                state,
                s["TrialObjectDefinitions"] + i * 4,
                struct.pack("<HBB", flag, 10, 0),
            )
        if scenario:
            for row, column in itertools.product(range(32), repeat=2):
                action = (0, 2, 4, 8, 0x10, 0x20, 0x40, 0x400)[(row + column) % 8]
                set_cell(
                    state,
                    s,
                    row,
                    column,
                    action=action,
                    orientation=(row + column) % 4,
                    low=6,
                    high=2,
                )
            for i in range(12):
                row, column = 2 + i * 2, 2 + (i * 5) % 27
                set_cell(
                    state,
                    s,
                    row,
                    column,
                    model=i,
                    action=0x4000 if i == 0 else 0x5000 if i == 1 else 0,
                    high=2,
                    low=6,
                    rotation=i % 4,
                )
            if scenario == 2:
                # An empty final chunk leaves zero-filled spare capacity behind.
                for row, column in itertools.product(range(24, 32), repeat=2):
                    set_cell(state, s, row, column, high=6)
        oracle = Expected(machines, component, s, state)
        for cycle in range(2):
            oracle.install()
            oracle.build()
            oracle.check("BuildTrialCollisionMap", ())
            counts["maps"] += 1
            nodes = oracle.value(s["TrialTerrainBuildScratch"], "<I")
            counts["queries"] += query_checks(machines, s, state)
            oracle.install()
            for name in ("MapStaticObjects", "MapDynamicObjects", "MapObjectActions"):
                oracle.memory("free", oracle.value(s[name], "<I"))
            oracle.check("FreeMapObjects", ())
            oracle.install()
            oracle.memory("free", nodes)
            oracle.check("vfree", (nodes,))
            counts["cleanups"] += 1
    return counts


def main():
    specs = json.loads((ROOT / "config/images.json").read_text())
    original, rebuilt = verified_images("trial.exe", specs)
    s = bindings()
    s["MemoryBase"] = 0x800DB000
    sources = independent_sources(s)
    at = (max(at + len(code) for at, code, _ in sources) + 15) & ~15
    for stem, name, gp in (
        ("terrain_nodes", "BuildTrialTerrainNodes", ()),
        ("terrain_publish", "PublishTrialCollisionMap", ("CurrentTerrain",)),
        ("map_trap_target", "FindTrialTrapTarget", ()),
        ("map_trap_covered", "IsTrialTrapCovered", ()),
        ("map_object_init", "InitTrialMapObjects", loading.GP),
        ("map_footprint_query", "GetTrialObjectFootprint", ()),
        ("map_footprint_extend", "ExtendTrialObjectFootprint", ()),
        ("map_terrain_shade", "ShadeTrialTerrainModel", ()),
    ):
        code = compile_fixture(
            ROOT / f"nonmatching/trial.exe/{stem}.c", at, gp, target="trial.exe"
        )
        sources.append((at, code, [(s[name], 0)]))
        print(f"Independent {name}: {len(code)} bytes", flush=True)
        at = (at + len(code) + 15) & ~15
    gp = int(specs["trial.exe"]["gp"], 0)
    machines = [CollisionMachine(image, s, gp) for image in (original, rebuilt)]
    machines.append(CollisionMachine(rebuilt, s, gp, sources))
    component = ThinkingMachine(original, gp=gp, sqrt_address=s["SquareRoot0"])
    for check in (node_checks, cell_checks, publish_checks, lifetime_checks):
        print(f"{check.__name__}: {check(machines, component, s)}", flush=True)
    if any(machine.totals != machines[0].totals for machine in machines[1:]):
        raise ValueError("collision builder call totals differ")
    print(
        f"Trial collision build: {len(sources)} independent units; calls={dict(machines[0].totals)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
