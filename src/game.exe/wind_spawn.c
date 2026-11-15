#include "effect.h"

int rand(void);

void SpawnLeaves(VECTOR *position, VECTOR *wind, int count, int concentrated)
{
    QuadEffect *quads;
    int i, j, horizontal_mask;
    int vertical_mask;

    if (concentrated == 0) {
        horizontal_mask = 16383;
        vertical_mask = 8191;
    } else {
        horizontal_mask = 4095;
        vertical_mask = 4095;
    }
    for (i = 0; i < count; i++) {
        quads = CreateQuadEffect();
        quads->parent = 0;
        quads->position = *position;
        quads->count = 8;
        quads->quad = &LeavesQuad;
        quads->blend = 1;
        setVector(&quads->corners[0], -80, -80, 0);
        setVector(&quads->corners[1], 80, -80, 0);
        setVector(&quads->corners[2], -80, 80, 0);
        setVector(&quads->corners[3], 80, 80, 0);
        for (j = 0; j < 8; j++) {
            quads->offsets[j].vx = (rand() & horizontal_mask) - ((horizontal_mask + 1) >> 1);
            quads->offsets[j].vy = -(rand() & vertical_mask);
            quads->offsets[j].vz = (rand() & horizontal_mask) - ((horizontal_mask + 1) >> 1);
            quads->rotation[j].vy = rand() & 4095;
            quads->velocity[j].vx = (wind->vx >> 3) + (rand() & 127) - 64;
            quads->velocity[j].vz = (wind->vz >> 3) + (rand() & 127) - 64;
            quads->velocity[j].vy = (wind->vy >> 3) + (rand() & 63);
            quads->rotation[j].vx = rand() & 4095;
            quads->rotation[j].vz = rand() & 4095;
        }
        quads->age = -4 * count;
        quads->lifetime = 120;
        quads->motion = UpdateWindQuads;
    }
}

void SpawnWindDebris(VECTOR *position, VECTOR *wind, int count)
{
    QuadEffect *quads;
    int i, j;

    for (i = 0; i < count; i++) {
        quads = CreateQuadEffect();
        quads->parent = 0;
        quads->position = *position;
        quads->count = 8;
        quads->quad = &WindDebrisQuad;
        quads->blend = 1;
        setVector(&quads->corners[0], -80, -80, 0);
        setVector(&quads->corners[1], 80, -80, 0);
        setVector(&quads->corners[2], -80, 80, 0);
        setVector(&quads->corners[3], 80, 80, 0);
        for (j = 0; j < 8; j++) {
            quads->offsets[j].vx = (rand() & 16383) - 8192;
            quads->offsets[j].vy = -(rand() & 8191);
            quads->offsets[j].vz = (rand() & 16383) - 8192;
            quads->rotation[j].vy = rand() & 4095;
            quads->velocity[j].vx = (wind->vx >> 3) + (rand() & 127) - 64;
            quads->velocity[j].vz = (wind->vz >> 3) + (rand() & 127) - 64;
            quads->velocity[j].vy = (wind->vy >> 3) + (rand() & 63);
            quads->rotation[j].vx = rand() & 4095;
            quads->rotation[j].vz = rand() & 4095;
        }
        quads->age = -4 * count;
        quads->lifetime = 120;
        quads->motion = UpdateWindQuads;
    }
}
