#include "trial_map.h"

#define SetNodeBounds() \
    node->x1 = x; \
    node->z1 = z - 200; \
    node->x2 = x + 200; \
    node->z2 = z

#define FinishNode() \
    node->division = -1; \
    node++; \
    count++

int BuildTrialTerrainNodes(TerrainNode *node, short column, short row)
{
    int i, j, x, z, start_x, count = 0, height;
    short kind, variant;
    TrialMapCell *cell, *cells;

    column *= 8;
    row *= 8;
    cells = &TrialMapLayout[row][column];
    z = (32000 - row * 2000) / 10;
    start_x = column * 200 - 3200;
    for (j = 0; j < 8; j++, z -= 200, cells += 32) {
        cell = cells;
        x = start_x;
        for (i = 0; i < 8; i++, cell++, x += 200) {
            if (cell->action & 6) {
                if (cell->terrain_rotation == 0) {
                    node->dy = cell->action & 2 ? -100 : -200;
                    node->y = -((cell->heights >> 8) - (cell->action & 2 ? 1 : 2)) * 100;
                    node->material = 0xc000;
                } else if (cell->terrain_rotation == 1) {
                    node->dy = cell->action & 2 ? -100 : -200;
                    node->y = -((cell->heights >> 8) - (cell->action & 2 ? 1 : 2)) * 100;
                    node->material = 0x8000;
                } else if (cell->terrain_rotation == 2) {
                    node->dy = cell->action & 2 ? 100 : 200;
                    node->y = -(cell->heights >> 8) * 100;
                    node->material = 0xc000;
                } else {
                    node->dy = cell->action & 2 ? 100 : 200;
                    node->y = -(cell->heights >> 8) * 100;
                    node->material = 0x8000;
                }
                SetNodeBounds();
                FinishNode();
            } else if (cell->action & 0x488) {
                if (cell->action != 0x400) {
                    node->dy = 0;
                    node->y = 0;
                    SetNodeBounds();
                    node->material = 0x200;
                    FinishNode();
                } else if (cell->object != 63 &&
                    ((TrialObjectDefinitions[cell->object].flags & 0xf000) == 0x1000 ||
                     (TrialObjectDefinitions[cell->object].flags & 0xf000) == 0x2000)) {
                    node->dy = 0;
                    node->y = 0;
                    SetNodeBounds();
                    node->material = 0x400;
                    FinishNode();
                }
                node->dy = 0;
                node->y = (cell->heights & 255) * 100;
                SetNodeBounds();
                if (cell->action == 8)
                    node->material = 0x300;
                else if (cell->action == 0x400)
                    node->material = 0;
                else {
                    node->y = 1500;
                    node->material = 0x400;
                }
                FinishNode();
            } else if (cell->action & 0x30) {
                kind = 0;
                variant = TrialObjectDefinitions[cell->object].flags & 0xf0;
                if (cell->object != 63 && variant != 0x50 &&
                    (TrialObjectDefinitions[cell->object].flags & 15)) {
                    kind = TrialObjectDefinitions[cell->object].flags & 15;
                    height = (cell->heights >> 8) * 100 +
                        TrialObjectDefinitions[cell->object].heights.bytes.height * 10;
                    if (height <= 600) {
                        node->dy = 0;
                        node->y = -height;
                        SetNodeBounds();
                        node->material = 0;
                        FinishNode();
                    }
                }
                if (-(cell->heights >> 8) * 100 >= -599 && kind != 3) {
                    node->dy = 0;
                    node->y = -(cell->heights >> 8) * 100;
                    SetNodeBounds();
                    node->material = 0;
                    FinishNode();
                }
                node->dy = 0;
                node->y = 0;
                SetNodeBounds();
                node->material = 0x100;
                FinishNode();
                node->dy = 0;
                node->y = (cell->heights & 255) * 100;
                SetNodeBounds();
                if (cell->action == 0x10)
                    node->material = 0x300;
                else
                    node->material = 0;
                FinishNode();
            } else if (cell->action & 0x40) {
                if (cell->object != 63 &&
                    ((TrialObjectDefinitions[cell->object].flags & 0xf000) == 0x1000 ||
                     (TrialObjectDefinitions[cell->object].flags & 0xf000) == 0x2000)) {
                    node->dy = 0;
                    node->y = 0;
                    SetNodeBounds();
                    node->material = 0x400;
                    FinishNode();
                }
                node->dy = 0;
                node->y = 3000;
                SetNodeBounds();
                node->material = 0x400;
                FinishNode();
            } else if ((cell->heights >> 8) < 6) {
                kind = 0;
                variant = TrialObjectDefinitions[cell->object].flags & 0xf0;
                if (cell->object != 63 && variant != 0x50 &&
                    (TrialObjectDefinitions[cell->object].flags & 15)) {
                    kind = TrialObjectDefinitions[cell->object].flags & 15;
                    height = (cell->heights >> 8) * 100 +
                        TrialObjectDefinitions[cell->object].heights.bytes.height * 10;
                    if (height <= 600) {
                        node->dy = 0;
                        node->y = -height;
                        SetNodeBounds();
                        node->material = 0;
                        FinishNode();
                    }
                }
                if (kind != 3) {
                    node->dy = 0;
                    node->y = -(cell->heights >> 8) * 100;
                    SetNodeBounds();
                    node->material = 0;
                    FinishNode();
                }
            }
        }
    }
    return count;
}

#undef SetNodeBounds
#undef FinishNode
