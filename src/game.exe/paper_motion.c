#include "effect.h"

void UpdateOutwardPaper(void *payload)
{
    QuadEffect *quads = (QuadEffect *)payload;
    VECTOR direction;
    int i;

    for (i = 0; i < quads->count; i++) {
        quads->rotation[i].vx += 341;
        quads->rotation[i].vz += 113;
        quads->offsets[i].vy += 40;
        quads->rotation[i].vy += 240 - (unsigned short)quads->age * 4;
        GetMoveVector(&direction, quads->offsets[i].radius, 0, quads->rotation[i].vy);
        quads->offsets[i].vx = direction.vx >> 12;
        quads->offsets[i].vz = direction.vz >> 12;
    }
}

void UpdateRisingPaper(void *payload)
{
    QuadEffect *quads = (QuadEffect *)payload;
    VECTOR direction;
    int i;

    for (i = 0; i < quads->count; i++) {
        quads->rotation[i].vx += 341;
        quads->rotation[i].vz += 113;
        quads->rotation[i].vy += (quads->age + 10) * 11;
        GetMoveVector(&direction, quads->offsets[i].radius, 0, quads->rotation[i].vy);
        quads->offsets[i].vx = direction.vx >> 12;
        quads->offsets[i].vz = direction.vz >> 12;
        if (quads->velocity[i].vy > 0) {
            quads->offsets[i].vy += quads->velocity[i].vy;
            quads->velocity[i].vy -= 10;
        }
    }
    if (quads->age >= quads->lifetime - 1) {
        quads->lifetime = 60;
        quads->age = 0;
        quads->motion = UpdateOutwardPaper;
    }
}

void UpdateBurstPaper(void *payload)
{
    QuadEffect *quads = (QuadEffect *)payload;
    VECTOR direction;
    int i;

    if (quads->age < 0)
        return;
    for (i = 0; i < quads->count; i++) {
        quads->rotation[i].vx += 341;
        quads->rotation[i].vz += 113;
        quads->rotation[i].vy += (quads->age >> 2) * 11;
        quads->offsets[i].radius += quads->velocity[i].vx;
        GetMoveVector(&direction, quads->offsets[i].radius, 0, quads->rotation[i].vy);
        quads->offsets[i].vx = direction.vx >> 12;
        quads->offsets[i].vz = direction.vz >> 12;
        quads->offsets[i].vy += quads->velocity[i].vy;
        quads->velocity[i].vy += 5;
    }
    if (quads->age >= quads->lifetime - 1) {
        quads->lifetime = 15;
        quads->age = 0;
        quads->motion = UpdateRisingPaper;
    }
}

void UpdateScatteredPaper(void *payload)
{
    QuadEffect *quads = (QuadEffect *)payload;
    int i;

    if (quads->age < 0)
        return;
    for (i = 0; i < quads->count; i++) {
        quads->rotation[i].vx += 341;
        quads->rotation[i].vz += 113;
        quads->offsets[i].vx += quads->velocity[i].vx;
        quads->offsets[i].vz += quads->velocity[i].vz;
        quads->offsets[i].vy += quads->velocity[i].vy;
        quads->velocity[i].vy += 5;
    }
}
