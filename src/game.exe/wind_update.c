#include "effect.h"

int abs(int value);

void UpdateWindQuads(void *payload)
{
    QuadEffect *quads = (QuadEffect *)payload;
    int i;

    if (quads->age < 0)
        return;
    for (i = 0; i < quads->count; i++) {
        quads->rotation[i].vx += abs(quads->velocity[i].vx) * 4;
        quads->rotation[i].vz += 113;
        quads->offsets[i].vx += quads->velocity[i].vx >> 2;
        quads->offsets[i].vz += quads->velocity[i].vz >> 2;
        quads->offsets[i].vy += quads->velocity[i].vy >> 2;
        quads->velocity[i].vx += quads->velocity[i].vx >> 7;
        quads->velocity[i].vz += quads->velocity[i].vz >> 7;
    }
}
