#include "trial_map.h"

void ApplyTrialObjectFootprint(TerrainNode *nodes, int count, int row, int column,
                               short model)
{
    short kind = TrialObjectDefinitions[model].flags & TRIAL_OBJECT_DETAIL_MASK;
    TerrainNode *ground;
    int i, height, x, z;
    short rotation;
    short mask; /* Other nonzero kinds retain the original unwritten mask. */

    if (kind == TRIAL_FOOTPRINT_NONE || kind == TRIAL_FOOTPRINT_FULL)
        return;
    ground = 0;
    i = 0;
    height = -((TrialMapLayout[row][column].heights >> 8) * 100);
    rotation = TrialMapLayout[row][column].object_rotation;
    x = -((16 - column) * 200) + 100;
    z = (16 - row) * 200 - 100;
    for (; i < count; i++) {
        if (nodes[i].x1 < x && x < nodes[i].x2 &&
            nodes[i].z1 < z && z < nodes[i].z2 && nodes[i].y == height) {
            ground = &nodes[i];
            break;
        }
    }
    if (!ground)
        return;
    if (kind == TRIAL_FOOTPRINT_CENTER) {
        mask = TRIAL_FOOTPRINT_CENTER_MASK;
        ground->coverage_mask = ~mask;
        ground->material |= TERRAIN_MASKED_RECTANGLE;
    } else if (kind == TRIAL_FOOTPRINT_STRIP) {
        if (rotation == 0 || rotation == 2)
            mask = TRIAL_FOOTPRINT_X_STRIP_MASK;
        else
            mask = TRIAL_FOOTPRINT_Z_STRIP_MASK;
        ground->coverage_mask = ~mask;
        ground->material |= TERRAIN_MASKED_RECTANGLE;
    } else if (kind == TRIAL_FOOTPRINT_HALF) {
        if (rotation == 0)
            mask = TRIAL_FOOTPRINT_LOW_Z_MASK;
        else if (rotation == 1)
            mask = TRIAL_FOOTPRINT_LOW_X_MASK;
        else if (rotation == 2)
            mask = TRIAL_FOOTPRINT_HIGH_Z_MASK;
        else
            mask = TRIAL_FOOTPRINT_HIGH_X_MASK;
        ground->coverage_mask = ~mask;
        ground->material |= TERRAIN_MASKED_RECTANGLE;
    }
    height -= TrialObjectDefinitions[model].heights.bytes.height * 10;
    if (height < -600)
        return;
    for (i = 0; i < count; i++) {
        if (nodes[i].x1 < x && x < nodes[i].x2 &&
            nodes[i].z1 < z && z < nodes[i].z2 && nodes[i].y == height) {
            nodes[i].coverage_mask = mask;
            nodes[i].material |= TERRAIN_MASKED_RECTANGLE;
            return;
        }
    }
}
