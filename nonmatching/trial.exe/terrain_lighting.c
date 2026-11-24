#include "trial_map.h"

void *memset(void *target, int value, unsigned int bytes);
int rand(void);

void UpdateTrialTerrainLighting(short column, short row, short variation)
{
    TrialMapCell *neighbors[9], *cells[4], *cell;
    short heights[9][2], *corners[4];
    short above, equal, bias;
    int i, corner, level, layer;
    TrialTerrainLightSamples *output;

    for (i = 8; i >= 0; i--)
        neighbors[i] = 0;
    memset(heights, 0, sizeof(heights));
    cell = &TrialMapLayout[row][column];
    GetTrialTerrainLightHeights(cell, heights[4]);
    if (column != 0) {
        neighbors[3] = &TrialMapLayout[row][column - 1];
        GetTrialTerrainLightHeights(neighbors[3], heights[3]);
        if (row != 0) {
            neighbors[0] = &TrialMapLayout[row - 1][column - 1];
            GetTrialTerrainLightHeights(neighbors[0], heights[0]);
        }
        if (row != 31) {
            neighbors[6] = &TrialMapLayout[row + 1][column - 1];
            GetTrialTerrainLightHeights(neighbors[6], heights[6]);
        }
    }
    if (column != 31) {
        neighbors[5] = &TrialMapLayout[row][column + 1];
        GetTrialTerrainLightHeights(neighbors[5], heights[5]);
        if (row != 0) {
            neighbors[2] = &TrialMapLayout[row - 1][column + 1];
            GetTrialTerrainLightHeights(neighbors[2], heights[2]);
        }
        if (row != 31) {
            neighbors[8] = &TrialMapLayout[row + 1][column + 1];
            GetTrialTerrainLightHeights(neighbors[8], heights[8]);
        }
    }
    if (row != 0) {
        neighbors[1] = &TrialMapLayout[row - 1][column];
        GetTrialTerrainLightHeights(neighbors[1], heights[1]);
    }
    if (row != 31) {
        neighbors[7] = &TrialMapLayout[row + 1][column];
        GetTrialTerrainLightHeights(neighbors[7], heights[7]);
    }
    for (corner = 0; corner < 4; corner++) {
        if (corner == 0) {
            corners[0] = heights[0];
            corners[1] = heights[1];
            corners[2] = heights[3];
            corners[3] = heights[4];
            output = &TrialTerrainWorkspace[row * 33 + column];
            cells[0] = neighbors[0];
            cells[1] = neighbors[1];
            cells[2] = neighbors[3];
            cells[3] = cell;
        } else if (corner == 1) {
            corners[0] = heights[1];
            corners[1] = heights[2];
            corners[2] = heights[4];
            corners[3] = heights[5];
            output = &TrialTerrainWorkspace[row * 33 + column + 1];
            cells[0] = neighbors[1];
            cells[1] = neighbors[2];
            cells[2] = cell;
            cells[3] = neighbors[5];
        } else if (corner == 2) {
            corners[0] = heights[3];
            corners[1] = heights[4];
            corners[2] = heights[6];
            corners[3] = heights[7];
            output = &TrialTerrainWorkspace[(row + 1) * 33 + column];
            cells[0] = neighbors[3];
            cells[1] = cell;
            cells[2] = neighbors[6];
            cells[3] = neighbors[7];
        } else {
            corners[0] = heights[4];
            corners[1] = heights[5];
            corners[2] = heights[7];
            corners[3] = heights[8];
            output = &TrialTerrainWorkspace[(row + 1) * 33 + column + 1];
            cells[0] = cell;
            cells[1] = neighbors[5];
            cells[2] = neighbors[7];
            cells[3] = neighbors[8];
        }
        for (i = 0; i < 11; i++) {
            layer = i >= 6;
            above = equal = bias = 0;
            level = TrialTerrainLightHeights[i];
            if (level < corners[0][layer] &&
                (!(cells[0]->action & 2) || level < corners[0][layer] - 1 ||
                 (level == corners[0][layer] - 1 &&
                  (cells[0]->terrain_rotation == 1 || cells[0]->terrain_rotation == 2))))
                above |= 1;
            if (level < corners[1][layer] &&
                (!(cells[1]->action & 2) || level < corners[1][layer] - 1 ||
                 (level == corners[1][layer] - 1 &&
                  (cells[1]->terrain_rotation == 2 || cells[1]->terrain_rotation == 3))))
                above |= 2;
            if (level < corners[2][layer] &&
                (!(cells[2]->action & 2) || level < corners[2][layer] - 1 ||
                 (level == corners[2][layer] - 1 && cells[2]->terrain_rotation < 2)))
                above |= 4;
            if (level < corners[3][layer] &&
                (!(cells[3]->action & 2) || level < corners[3][layer] - 1 ||
                 (level == corners[3][layer] - 1 &&
                  (cells[3]->terrain_rotation == 0 || cells[3]->terrain_rotation == 3))))
                above |= 8;
            if (level == corners[0][layer] &&
                (!(cells[0]->action & 2) || cells[0]->terrain_rotation == 1 ||
                 cells[0]->terrain_rotation == 2))
                equal |= 1;
            if (level == corners[1][layer] &&
                (!(cells[1]->action & 2) || cells[1]->terrain_rotation == 2 ||
                 cells[1]->terrain_rotation == 3))
                equal |= 2;
            if (level == corners[2][layer] &&
                (!(cells[2]->action & 2) || cells[2]->terrain_rotation < 2))
                equal |= 4;
            if (level == corners[3][layer] &&
                (!(cells[3]->action & 2) || cells[3]->terrain_rotation == 0 ||
                 cells[3]->terrain_rotation == 3))
                equal |= 8;
            if (above && equal)
                bias = -32;
            if (above == 1 || above == 8)
                bias += 48;
            else if (above == 2 || above == 4)
                bias -= 32;
            if (variation && ((!above && equal == 15) || above == 15))
                if (rand() % 6 == 0)
                    bias -= 16 + rand() % (TrialTerrainLightBase[i] >> 2);
            output->shade[i] = ClampInt(0, 255,
                TrialTerrainLightBase[i] + TrialTerrainLightMaskOffsets[above] + bias);
        }
    }
}
