#include "trial_map.h"

void InitTrialTerrainCell(TerrainNode *nodes, TerrainCell *cell, int count)
{
    TerrainNode *at_height[64], temporary;
    int i, matched;
    short height;

    cell->minimum = 700;
    cell->nodes = nodes;
    cell->count = count;
    cell->maximum = -400;
    cell->starts[0] = cell->starts[1] = cell->starts[2] = 0;
    for (i = 0; i < count; i++) {
        if (cell->minimum > nodes[i].y)
            cell->minimum = nodes[i].y;
        if (cell->maximum < nodes[i].y)
            cell->maximum = nodes[i].y;
    }
    /* Only heights on this fifty-unit sequence are grouped at the front. */
    for (height = cell->minimum; height <= cell->maximum; height += 50) {
        matched = 0;
        for (i = 0; i < count; i++) {
            if (nodes[i].y == height)
                at_height[matched++] = &nodes[i];
        }
        if (matched) {
            for (i = 0; i < matched; i++) {
                temporary = nodes[i];
                nodes[i] = *at_height[i];
                *at_height[i] = temporary;
            }
            nodes += matched;
            count -= matched;
        }
    }
    if (cell->minimum != cell->maximum) {
        height = cell->minimum + (cell->maximum - cell->minimum) / 4;
        for (i = 0; i < cell->count; i++) {
            if (cell->nodes[i].y >= height) {
                cell->starts[0] = i;
                break;
            }
        }
        height += (cell->maximum - cell->minimum) / 4;
        for (i = 0; i < cell->count; i++) {
            if (cell->nodes[i].y >= height) {
                cell->starts[1] = i;
                break;
            }
        }
        height += (cell->maximum - cell->minimum) / 4;
        for (i = 0; i < cell->count; i++) {
            if (cell->nodes[i].y >= height) {
                cell->starts[2] = i;
                break;
            }
        }
    }
}
