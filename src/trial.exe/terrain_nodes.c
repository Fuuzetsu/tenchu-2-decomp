#include "trial_map.h"

static inline void SetTrialTerrainNodeBounds(TerrainNode *node, short x, int z)
{
    node->x1 = x;
    node->z1 = z - TRIAL_COLLISION_TILE_SIZE;
    node->x2 = x + TRIAL_COLLISION_TILE_SIZE;
    node->z2 = z;
}

/* Emit each eight-by-eight chunk in row order. Layer order is consumed by
 * collision-map publication; the caller separately estimates the capacity. */
int BuildTrialTerrainNodes(TerrainNode *node, short column, short row)
{
    int cell_column, cell_row, z, start_x, node_count = 0, object_height;
    short x, object_shape, object_variant;
    TrialMapCell *cell, *row_cells;

    /* Chunk origins and X retain the original short wraparound. */
    column *= TRIAL_TERRAIN_CHUNK_SIZE;
    row *= TRIAL_TERRAIN_CHUNK_SIZE;
    row_cells = &TrialMapLayout[row][column];
    z = (TRIAL_MAP_HALF_DEPTH - row * TRIAL_MAP_CELL_SIZE) / TERRAIN_COORDINATE_SCALE;
    start_x = column * TRIAL_COLLISION_TILE_SIZE - TRIAL_COLLISION_HALF_WIDTH;
    for (cell_row = 0; cell_row < TRIAL_TERRAIN_CHUNK_SIZE;
         row_cells += TRIAL_MAP_COLUMNS, cell_row++, z -= TRIAL_COLLISION_TILE_SIZE) {
        cell = row_cells;
        x = start_x;
        for (cell_column = 0; cell_column < TRIAL_TERRAIN_CHUNK_SIZE;
             x += TRIAL_COLLISION_TILE_SIZE, cell_column++, cell++) {
            if (cell->action & TRIAL_TERRAIN_SLOPES) {
                if (cell->terrain_rotation == 0) {
                    node->dy = cell->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL ?
                        -TRIAL_COLLISION_HEIGHT_STEP : -2 * TRIAL_COLLISION_HEIGHT_STEP;
                    node->y = -(((cell->heights >> 8) -
                        (cell->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL ? 1 : 2)) * TRIAL_COLLISION_HEIGHT_STEP);
                    node->material = (short)TERRAIN_SLOPE_Z;
                } else if (cell->terrain_rotation == 1) {
                    node->dy = cell->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL ?
                        -TRIAL_COLLISION_HEIGHT_STEP : -2 * TRIAL_COLLISION_HEIGHT_STEP;
                    node->y = -(((cell->heights >> 8) -
                        (cell->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL ? 1 : 2)) * TRIAL_COLLISION_HEIGHT_STEP);
                    node->material = (short)TERRAIN_SLOPE_X;
                } else if (cell->terrain_rotation == 2) {
                    node->dy = cell->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL ?
                        TRIAL_COLLISION_HEIGHT_STEP : 2 * TRIAL_COLLISION_HEIGHT_STEP;
                    node->y = -((cell->heights >> 8) * TRIAL_COLLISION_HEIGHT_STEP);
                    node->material = (short)TERRAIN_SLOPE_Z;
                } else {
                    node->dy = cell->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL ?
                        TRIAL_COLLISION_HEIGHT_STEP : 2 * TRIAL_COLLISION_HEIGHT_STEP;
                    node->y = -((cell->heights >> 8) * TRIAL_COLLISION_HEIGHT_STEP);
                    node->material = (short)TERRAIN_SLOPE_X;
                }
                SetTrialTerrainNodeBounds(node, x, z);
                node->coverage_mask = TERRAIN_COVERAGE_FULL;
                node++;
                node_count++;
            } else if (cell->action & (TRIAL_TERRAIN_WATER | TRIAL_TERRAIN_WHIRLPOOL |
                                       TRIAL_TERRAIN_UNDERGROUND)) {
                if (cell->action != TRIAL_TERRAIN_UNDERGROUND) {
                    node->dy = 0;
                    node->y = 0;
                    SetTrialTerrainNodeBounds(node, x, z);
                    node->material = TERRAIN_WATER;
                    node->coverage_mask = TERRAIN_COVERAGE_FULL;
                    node++;
                    node_count++;
                } else if (cell->object != TRIAL_MAP_NO_OBJECT &&
                    ((TrialObjectDefinitions[cell->object].flags & TRIAL_OBJECT_ACTION_MASK) == TRIAL_OBJECT_SINKING_FLOOR ||
                     (TrialObjectDefinitions[cell->object].flags & TRIAL_OBJECT_ACTION_MASK) == TRIAL_OBJECT_BREAKING_FLOOR)) {
                    node->dy = 0;
                    node->y = 0;
                    SetTrialTerrainNodeBounds(node, x, z);
                    node->material = TERRAIN_EFFECT;
                    node->coverage_mask = TERRAIN_COVERAGE_FULL;
                    node++;
                    node_count++;
                }
                node->dy = 0;
                node->y = (cell->heights & 255) * TRIAL_COLLISION_HEIGHT_STEP;
                SetTrialTerrainNodeBounds(node, x, z);
                /* These are exact action values, not independent flag tests. */
                if (cell->action == TRIAL_TERRAIN_WATER)
                    node->material = TERRAIN_SUBMERGED;
                else if (cell->action == TRIAL_TERRAIN_UNDERGROUND)
                    node->material = TERRAIN_GROUND;
                else {
                    node->y = 1500;
                    node->material = TERRAIN_EFFECT;
                }
                node->coverage_mask = TERRAIN_COVERAGE_FULL;
                node++;
                node_count++;
            } else if (cell->action & (TRIAL_TERRAIN_OVER_WATER | TRIAL_TERRAIN_CAVE)) {
                /* Shape 3 suppresses the ground even when its top exceeds 600. */
                object_shape = TRIAL_FOOTPRINT_NONE;
                /* Keep the definition read before testing NO_OBJECT, as in
                 * the ordinary ground branch below. */
                object_variant = TrialObjectDefinitions[cell->object].flags & TRIAL_OBJECT_VARIANT_MASK;
                if (cell->object != TRIAL_MAP_NO_OBJECT && object_variant != TRIAL_OBJECT_CONTAINER) {
                    object_shape = TrialObjectDefinitions[cell->object].flags;
                    object_shape &= TRIAL_OBJECT_DETAIL_MASK;
                    if (object_shape) {
                        object_height = (cell->heights >> 8) * TRIAL_COLLISION_HEIGHT_STEP +
                            TrialObjectDefinitions[cell->object].heights.bytes.height * 10;
                        if (object_height <= 600) {
                            node->dy = 0;
                            node->y = -object_height;
                            SetTrialTerrainNodeBounds(node, x, z);
                            node->material = TERRAIN_GROUND;
                            node->coverage_mask = TERRAIN_COVERAGE_FULL;
                            node++;
                            node_count++;
                        }
                    }
                }
                if (-((cell->heights >> 8) * TRIAL_COLLISION_HEIGHT_STEP) >= -599 &&
                    object_shape != TRIAL_FOOTPRINT_FULL) {
                    node->dy = 0;
                    node->y = -((cell->heights >> 8) * TRIAL_COLLISION_HEIGHT_STEP);
                    SetTrialTerrainNodeBounds(node, x, z);
                    node->material = TERRAIN_GROUND;
                    node->coverage_mask = TERRAIN_COVERAGE_FULL;
                    node++;
                    node_count++;
                }
                node->dy = 0;
                node->y = 0;
                SetTrialTerrainNodeBounds(node, x, z);
                node->material = TERRAIN_BLOCKER;
                node->coverage_mask = TERRAIN_COVERAGE_FULL;
                node++;
                node_count++;
                node->dy = 0;
                node->y = (cell->heights & 255) * TRIAL_COLLISION_HEIGHT_STEP;
                SetTrialTerrainNodeBounds(node, x, z);
                if (cell->action == TRIAL_TERRAIN_OVER_WATER)
                    node->material = TERRAIN_SUBMERGED;
                else
                    node->material = TERRAIN_GROUND;
                node->coverage_mask = TERRAIN_COVERAGE_FULL;
                node++;
                node_count++;
            } else if (cell->action & TRIAL_TERRAIN_PIT) {
                if (cell->object != TRIAL_MAP_NO_OBJECT &&
                    ((TrialObjectDefinitions[cell->object].flags & TRIAL_OBJECT_ACTION_MASK) == TRIAL_OBJECT_SINKING_FLOOR ||
                     (TrialObjectDefinitions[cell->object].flags & TRIAL_OBJECT_ACTION_MASK) == TRIAL_OBJECT_BREAKING_FLOOR)) {
                    node->dy = 0;
                    node->y = 0;
                    SetTrialTerrainNodeBounds(node, x, z);
                    node->material = TERRAIN_EFFECT;
                    node->coverage_mask = TERRAIN_COVERAGE_FULL;
                    node++;
                    node_count++;
                }
                node->dy = 0;
                node->y = 3000;
                SetTrialTerrainNodeBounds(node, x, z);
                node->material = TERRAIN_EFFECT;
                node->coverage_mask = TERRAIN_COVERAGE_FULL;
                node++;
                node_count++;
            } else if ((short)(cell->heights >> 8) < 6) {
                object_shape = TRIAL_FOOTPRINT_NONE;
                object_variant = TrialObjectDefinitions[cell->object].flags & TRIAL_OBJECT_VARIANT_MASK;
                if (cell->object != TRIAL_MAP_NO_OBJECT && object_variant != TRIAL_OBJECT_CONTAINER) {
                    object_shape = TrialObjectDefinitions[cell->object].flags;
                    object_shape &= TRIAL_OBJECT_DETAIL_MASK;
                    if (object_shape) {
                        object_height = (short)(cell->heights >> 8) * TRIAL_COLLISION_HEIGHT_STEP +
                            TrialObjectDefinitions[cell->object].heights.bytes.height * 10;
                        if (object_height <= 600) {
                            node->dy = 0;
                            node->y = -object_height;
                            SetTrialTerrainNodeBounds(node, x, z);
                            node->material = TERRAIN_GROUND;
                            node->coverage_mask = TERRAIN_COVERAGE_FULL;
                            node++;
                            node_count++;
                        }
                    }
                }
                if (object_shape != TRIAL_FOOTPRINT_FULL) {
                    node->dy = 0;
                    node->y = -((cell->heights >> 8) * TRIAL_COLLISION_HEIGHT_STEP);
                    SetTrialTerrainNodeBounds(node, x, z);
                    node->material = TERRAIN_GROUND;
                    node->coverage_mask = TERRAIN_COVERAGE_FULL;
                    node++;
                    node_count++;
                }
            }
        }
    }
    return node_count;
}
