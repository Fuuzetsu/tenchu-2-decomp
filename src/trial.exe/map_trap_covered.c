#include "trial_map.h"

static inline TrialMapCell *GetTrapCell(TrialMapCell (*layout)[TRIAL_MAP_COLUMNS], int row,
                                      int column)
{
    return (TrialMapCell *)((char *)layout +
                           (column * sizeof(**layout) + row * sizeof(*layout)));
}

static inline int ProbeCoordinate(int distance, int offset, int center)
{
    return distance + (offset + center);
}

int IsTrialTrapCovered(TerrainNode *nodes, int count, int row, int column)
{
    int i = 0;
    TrialMapCell *cell = GetTrapCell(TrialMapLayout, row, column);
    int x = ProbeCoordinate(-((TRIAL_MAP_COLUMNS / 2 - column) * TRIAL_COLLISION_TILE_SIZE),
                            TrialTrapProbeOffsets[cell->terrain_rotation][0],
                            TRIAL_COLLISION_HALF_TILE_SIZE);
    int z = ProbeCoordinate((TRIAL_MAP_ROWS / 2 - row) * TRIAL_COLLISION_TILE_SIZE,
                            TrialTrapProbeOffsets[cell->terrain_rotation][1],
                            -TRIAL_COLLISION_HALF_TILE_SIZE);
    int y = -((cell->heights >> 8) * TRIAL_COLLISION_HEIGHT_STEP) +
        TRIAL_COLLISION_HEIGHT_STEP / 2;

    for (; i < count; i++) {
        if (nodes[i].x1 < x && x < nodes[i].x2 &&
            nodes[i].z1 < z && z < nodes[i].z2 && nodes[i].y < y)
            return 1;
    }
    return 0;
}
