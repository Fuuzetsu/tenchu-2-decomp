#include "trial_map.h"

static inline TrialMapCell *GetTrapCell(TrialMapCell (*layout)[32], int row,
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
    int x = ProbeCoordinate(-((16 - column) * 200),
                            TrialTrapProbeOffsets[cell->terrain_rotation][0], 100);
    int z = ProbeCoordinate((16 - row) * 200,
                            TrialTrapProbeOffsets[cell->terrain_rotation][1], -100);
    int y = -((cell->heights >> 8) * 100) + 50;

    for (; i < count; i++) {
        if (nodes[i].x1 < x && x < nodes[i].x2 &&
            nodes[i].z1 < z && z < nodes[i].z2 && nodes[i].y < y)
            return 1;
    }
    return 0;
}
