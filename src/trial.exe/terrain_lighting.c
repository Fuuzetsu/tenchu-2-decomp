#include "trial_map.h"

void *memset(void *target, int value, unsigned int bytes);
int rand(void);

/* Each neighboring cell contributes its two encoded height layers. */
typedef struct TrialCellLightHeights {
    short layer[2];
} TrialCellLightHeights;

void UpdateTrialTerrainLighting(short column, short row, short variation)
{
    TrialMapCell *neighbors[9], *cells[4], *cell;
    TrialCellLightHeights heights[9], *corners[4];
    short above, equal, bias, layer;
    int i, corner;
    TrialTerrainLightSamples *output;

    for (i = 8; i >= 0; i--)
        neighbors[i] = 0;
    memset(heights, 0, sizeof(heights));
    cell = &TrialMapLayout[row][column];
    GetTrialTerrainLightHeights(cell, heights[4].layer);
    if (column != 0) {
        neighbors[3] = &TrialMapLayout[row][column - 1];
        GetTrialTerrainLightHeights(neighbors[3], heights[3].layer);
        if (row != 0) {
            neighbors[0] = &TrialMapLayout[row - 1][column - 1];
            GetTrialTerrainLightHeights(neighbors[0], heights[0].layer);
        }
        if (row != TRIAL_MAP_ROWS - 1) {
            neighbors[6] = &TrialMapLayout[row + 1][column - 1];
            GetTrialTerrainLightHeights(neighbors[6], heights[6].layer);
        }
    }
    if (column != TRIAL_MAP_COLUMNS - 1) {
        neighbors[5] = &TrialMapLayout[row][column + 1];
        GetTrialTerrainLightHeights(neighbors[5], heights[5].layer);
        if (row != 0) {
            neighbors[2] = &TrialMapLayout[row - 1][column + 1];
            GetTrialTerrainLightHeights(neighbors[2], heights[2].layer);
        }
        if (row != TRIAL_MAP_ROWS - 1) {
            neighbors[8] = &TrialMapLayout[row + 1][column + 1];
            GetTrialTerrainLightHeights(neighbors[8], heights[8].layer);
        }
    }
    if (row != 0) {
        neighbors[1] = &TrialMapLayout[row - 1][column];
        GetTrialTerrainLightHeights(neighbors[1], heights[1].layer);
    }
    if (row != TRIAL_MAP_ROWS - 1) {
        neighbors[7] = &TrialMapLayout[row + 1][column];
        GetTrialTerrainLightHeights(neighbors[7], heights[7].layer);
    }
    for (corner = 0; corner < 4; corner++) {
        if (corner == 0) {
            corners[0] = &heights[0];
            corners[1] = &heights[1];
            corners[2] = &heights[3];
            corners[3] = &heights[4];
            output = &TrialTerrainLighting[column + row * TRIAL_TERRAIN_LIGHT_COLUMNS];
            cells[0] = neighbors[0];
            cells[1] = neighbors[1];
            cells[2] = neighbors[3];
            cells[3] = cell;
        } else if (corner == 1) {
            corners[0] = &heights[1];
            corners[1] = &heights[2];
            corners[2] = &heights[4];
            corners[3] = &heights[5];
            output = &TrialTerrainLighting[(column + 1) + row * TRIAL_TERRAIN_LIGHT_COLUMNS];
            cells[0] = neighbors[1];
            cells[1] = neighbors[2];
            cells[2] = cell;
            cells[3] = neighbors[5];
        } else if (corner == 2) {
            corners[0] = &heights[3];
            corners[1] = &heights[4];
            corners[2] = &heights[6];
            corners[3] = &heights[7];
            output = &TrialTerrainLighting[column + (row + 1) * TRIAL_TERRAIN_LIGHT_COLUMNS];
            cells[0] = neighbors[3];
            cells[1] = cell;
            cells[2] = neighbors[6];
            cells[3] = neighbors[7];
        } else {
            corners[0] = &heights[4];
            corners[1] = &heights[5];
            corners[2] = &heights[7];
            corners[3] = &heights[8];
            output = &TrialTerrainLighting[(column + 1) + (row + 1) * TRIAL_TERRAIN_LIGHT_COLUMNS];
            cells[0] = cell;
            cells[1] = neighbors[5];
            cells[2] = neighbors[7];
            cells[3] = neighbors[8];
        }
        /* The middle channel still uses the first height layer. */
        for (i = 0; i < TRIAL_TERRAIN_LIGHT_CHANNELS; i++) {
            if (i < 5)
                layer = 0;
            else
                layer = i >= 6;
            bias = above = equal = 0;
            if (TrialTerrainLightHeights[i] < corners[0]->layer[layer]) {
                if (!(cells[0]->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL))
                    above = 1;
                else if (TrialTerrainLightHeights[i] < corners[0]->layer[layer] - 1)
                    above = 1;
                else if (TrialTerrainLightHeights[i] == corners[0]->layer[layer] - 1 &&
                         (unsigned int)(cells[0]->terrain_rotation - 1) < 2)
                    above = 1;
            }
            if (TrialTerrainLightHeights[i] < corners[1]->layer[layer]) {
                if (!(cells[1]->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL))
                    above |= 2;
                else if (TrialTerrainLightHeights[i] < corners[1]->layer[layer] - 1)
                    above |= 2;
                else if (TrialTerrainLightHeights[i] == corners[1]->layer[layer] - 1 &&
                         (unsigned int)(cells[1]->terrain_rotation - 2) < 2)
                    above |= 2;
            }
            if (TrialTerrainLightHeights[i] < corners[2]->layer[layer]) {
                if (!(cells[2]->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL))
                    above |= 4;
                else if (TrialTerrainLightHeights[i] < corners[2]->layer[layer] - 1)
                    above |= 4;
                else if (TrialTerrainLightHeights[i] == corners[2]->layer[layer] - 1 &&
                         cells[2]->terrain_rotation < 2)
                    above |= 4;
            }
            if (TrialTerrainLightHeights[i] < corners[3]->layer[layer]) {
                if (!(cells[3]->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL))
                    above |= 8;
                else if (TrialTerrainLightHeights[i] < corners[3]->layer[layer] - 1)
                    above |= 8;
                else if (TrialTerrainLightHeights[i] == corners[3]->layer[layer] - 1 &&
                         (cells[3]->terrain_rotation == 0 || cells[3]->terrain_rotation == 3))
                    above |= 8;
            }
            if (TrialTerrainLightHeights[i] == corners[0]->layer[layer]) {
                if (!(cells[0]->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL))
                    equal |= 1;
                else if ((unsigned int)(cells[0]->terrain_rotation - 1) < 2)
                    equal |= 1;
            }
            if (TrialTerrainLightHeights[i] == corners[1]->layer[layer]) {
                if (!(cells[1]->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL))
                    equal |= 2;
                else if ((unsigned int)(cells[1]->terrain_rotation - 2) < 2)
                    equal |= 2;
            }
            if (TrialTerrainLightHeights[i] == corners[2]->layer[layer]) {
                if (!(cells[2]->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL))
                    equal |= 4;
                else if (cells[2]->terrain_rotation < 2)
                    equal |= 4;
            }
            if (TrialTerrainLightHeights[i] == corners[3]->layer[layer]) {
                if (!(cells[3]->action & TRIAL_TERRAIN_SLOPE_ONE_LEVEL))
                    equal |= 8;
                else if (cells[3]->terrain_rotation == 0 || cells[3]->terrain_rotation == 3)
                    equal |= 8;
            }
            if (above && equal)
                bias = -32;
            if (above == 1)
                bias += 48;
            else if (above == 8)
                bias += 48;
            else if (above == 2)
                bias -= 32;
            else if (above == 4)
                bias -= 32;
            if (variation && ((!above && equal == 15) || above == 15))
                bias -= rand() % 6 ? 0 :
                    16 + rand() % (TrialTerrainLightBase[i] >> 2);
            output->shade[i] = ClampInt(0, 255,
                TrialTerrainLightBase[i] + TrialTerrainLightMaskOffsets[above] + bias);
        }
    }
}
