#include "trial_map.h"

void FinalizeTrialObjectSurfaces(TerrainNode *nodes, int count)
{
    int i = 0, j;
    TerrainNode *ground, *raised;
    int x, z;

    for (; i < count; i++) {
        if (!(nodes[i].material & 0x4000) ||
            (unsigned short)(nodes[i].division + 1) < 2)
            continue;
        ground = &nodes[i];
        raised = 0;
        x = ground->x1 + 100;
        z = ground->z1 + 100;
        for (j = i + 1; j < count; j++) {
            if ((nodes[j].material & 0x4000) &&
                (unsigned short)(nodes[j].division + 1) >= 2 &&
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
