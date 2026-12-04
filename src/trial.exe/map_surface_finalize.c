#include "trial_map.h"

void FinalizeTrialObjectSurfaces(TerrainNode *nodes, int count)
{
    int i = 0, j;
    TerrainNode *ground, *raised;
    int x, z;

    /* Keep the bit test: it also admits Z slopes. The narrowing below skips
     * empty and full masks without treating other high-bit masks as negative. */
    for (; i < count; i++) {
        if (!(nodes[i].material & TERRAIN_MASKED_RECTANGLE) ||
            (unsigned short)(nodes[i].coverage_mask + 1) < 2)
            continue;
        ground = &nodes[i];
        raised = 0;
        x = ground->x1 + 100;
        z = ground->z1 + 100;
        for (j = i + 1; j < count; j++) {
            if ((nodes[j].material & TERRAIN_MASKED_RECTANGLE) &&
                (unsigned short)(nodes[j].coverage_mask + 1) >= 2 &&
                nodes[j].x1 < x && x < nodes[j].x2 &&
                nodes[j].z1 < z && z < nodes[j].z2) {
                raised = &nodes[j];
                break;
            }
        }
        if (!raised)
            ExtendTrialObjectFootprint(ground, 0);
        else {
            if (ground->y < raised->y)
                ExtendTrialObjectFootprint(raised, ground);
            else
                ExtendTrialObjectFootprint(ground, raised);
            i = j;
        }
    }
}
