#include "trial_map.h"

#define SET_NODE_BOUNDS() \
    node->x1 = x; \
    node->z1 = z - 200; \
    node->x2 = x + 200; \
    node->z2 = z

#define FINISH_NODE() \
    node->coverage_mask = TERRAIN_COVERAGE_FULL; \
    node++; \
    node_count++

/* Emit each eight-by-eight chunk in row order. Layer order is consumed by
 * collision-map publication; the caller separately estimates the capacity. */
int BuildTrialTerrainNodes(TerrainNode *node, short column, short row)
{
    int cell_column, cell_row, z, start_x, node_count = 0, object_height;
    short x, object_shape, object_variant;
    TrialMapCell *cell, *row_cells;

    /* Chunk origins and X retain the original short wraparound. */
    column *= 8;
    row *= 8;
    row_cells = &TrialMapLayout[row][column];
    z = (32000 - row * 2000) / 10;
    start_x = column * 200 - 3200;
    for (cell_row = 0; cell_row < 8; row_cells += 32, cell_row++, z -= 200) {
        cell = row_cells;
        x = start_x;
        for (cell_column = 0; cell_column < 8; x += 200, cell_column++, cell++) {
            if (cell->action & 6) {
                if (cell->terrain_rotation == 0) {
                    node->dy = cell->action & 2 ? -100 : -200;
                    node->y = -(((cell->heights >> 8) -
                        (cell->action & 2 ? 1 : 2)) * 100);
                    node->material = (short)TERRAIN_SLOPE_Z;
                } else if (cell->terrain_rotation == 1) {
                    node->dy = cell->action & 2 ? -100 : -200;
                    node->y = -(((cell->heights >> 8) -
                        (cell->action & 2 ? 1 : 2)) * 100);
                    node->material = (short)TERRAIN_SLOPE_X;
                } else if (cell->terrain_rotation == 2) {
                    node->dy = cell->action & 2 ? 100 : 200;
                    node->y = -((cell->heights >> 8) * 100);
                    node->material = (short)TERRAIN_SLOPE_Z;
                } else {
                    node->dy = cell->action & 2 ? 100 : 200;
                    node->y = -((cell->heights >> 8) * 100);
                    node->material = (short)TERRAIN_SLOPE_X;
                }
                SET_NODE_BOUNDS();
                FINISH_NODE();
            } else if (cell->action & 0x488) {
                if (cell->action != 0x400) {
                    node->dy = 0;
                    node->y = 0;
                    SET_NODE_BOUNDS();
                    node->material = TERRAIN_WATER;
                    FINISH_NODE();
                } else if (cell->object != 63 &&
                    ((TrialObjectDefinitions[cell->object].flags & 0xf000) == 0x1000 ||
                     (TrialObjectDefinitions[cell->object].flags & 0xf000) == 0x2000)) {
                    node->dy = 0;
                    node->y = 0;
                    SET_NODE_BOUNDS();
                    node->material = TERRAIN_EFFECT;
                    FINISH_NODE();
                }
                node->dy = 0;
                node->y = (cell->heights & 255) * 100;
                SET_NODE_BOUNDS();
                /* These are exact action values, not independent flag tests. */
                if (cell->action == 8)
                    node->material = TERRAIN_SUBMERGED;
                else if (cell->action == 0x400)
                    node->material = TERRAIN_GROUND;
                else {
                    node->y = 1500;
                    node->material = TERRAIN_EFFECT;
                }
                FINISH_NODE();
            } else if (cell->action & 0x30) {
                /* Shape 3 suppresses the ground even when its top exceeds 600. */
                object_shape = 0;
                object_variant = TrialObjectDefinitions[cell->object].flags & 0xf0;
                if (cell->object != 63 && object_variant != 0x50) {
                    object_shape = TrialObjectDefinitions[cell->object].flags;
                    object_shape &= 15;
                    if (object_shape) {
                        object_height = (cell->heights >> 8) * 100 +
                            TrialObjectDefinitions[cell->object].heights.bytes.height * 10;
                        if (object_height <= 600) {
                            node->dy = 0;
                            node->y = -object_height;
                            SET_NODE_BOUNDS();
                            node->material = TERRAIN_GROUND;
                            FINISH_NODE();
                        }
                    }
                }
                if (-((cell->heights >> 8) * 100) >= -599 && object_shape != 3) {
                    node->dy = 0;
                    node->y = -((cell->heights >> 8) * 100);
                    SET_NODE_BOUNDS();
                    node->material = TERRAIN_GROUND;
                    FINISH_NODE();
                }
                node->dy = 0;
                node->y = 0;
                SET_NODE_BOUNDS();
                node->material = TERRAIN_BLOCKER;
                FINISH_NODE();
                node->dy = 0;
                node->y = (cell->heights & 255) * 100;
                SET_NODE_BOUNDS();
                if (cell->action == 0x10)
                    node->material = TERRAIN_SUBMERGED;
                else
                    node->material = TERRAIN_GROUND;
                FINISH_NODE();
            } else if (cell->action & 0x40) {
                if (cell->object != 63 &&
                    ((TrialObjectDefinitions[cell->object].flags & 0xf000) == 0x1000 ||
                     (TrialObjectDefinitions[cell->object].flags & 0xf000) == 0x2000)) {
                    node->dy = 0;
                    node->y = 0;
                    SET_NODE_BOUNDS();
                    node->material = TERRAIN_EFFECT;
                    FINISH_NODE();
                }
                node->dy = 0;
                node->y = 3000;
                SET_NODE_BOUNDS();
                node->material = TERRAIN_EFFECT;
                FINISH_NODE();
            } else if ((short)(cell->heights >> 8) < 6) {
                object_shape = 0;
                object_variant = TrialObjectDefinitions[cell->object].flags & 0xf0;
                if (cell->object != 63 && object_variant != 0x50) {
                    object_shape = TrialObjectDefinitions[cell->object].flags;
                    object_shape &= 15;
                    if (object_shape) {
                        object_height = (short)(cell->heights >> 8) * 100 +
                            TrialObjectDefinitions[cell->object].heights.bytes.height * 10;
                        if (object_height <= 600) {
                            node->dy = 0;
                            node->y = -object_height;
                            SET_NODE_BOUNDS();
                            node->material = TERRAIN_GROUND;
                            FINISH_NODE();
                        }
                    }
                }
                if (object_shape != 3) {
                    node->dy = 0;
                    node->y = -((cell->heights >> 8) * 100);
                    SET_NODE_BOUNDS();
                    node->material = TERRAIN_GROUND;
                    FINISH_NODE();
                }
            }
        }
    }
    return node_count;
}

#undef SET_NODE_BOUNDS
#undef FINISH_NODE
