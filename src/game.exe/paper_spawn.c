#include "actor.h"
#include "effect.h"
#include "model.h"

int rand(void);

void SpawnActorPaper(Actor *actor, int kind)
{
    VECTOR velocity;
    VECTOR *position;
    QuadEffect *quads;
    int i, j;

    position = GetModelWorldPoint(&actor->model->parts[1].coord, 0);
    for (i = 0; i < 16; i++) {
        quads = CreateQuadEffect();
        quads->parent = 0;
        quads->position = *position;
        quads->quad = &PaperQuad;
        quads->count = 8;
        quads->blend = 1;
        setVector(&quads->corners[0], -80, -80, 0);
        setVector(&quads->corners[1], 80, -80, 0);
        setVector(&quads->corners[2], -80, 80, 0);
        setVector(&quads->corners[3], 80, 80, 0);
        if (kind == PAPER_EFFECT_OUTWARD) {
            for (j = 0; j < 8; j++) {
                quads->offsets[j].vx = (rand() & 2047) - 1024;
                quads->offsets[j].vz = (rand() & 2047) - 1024;
                quads->offsets[j].vy = -(rand() & 2047) + 512;
                quads->rotation[j].vx = rand() & 4095;
                quads->rotation[j].vy = rand() & 4095;
                quads->rotation[j].vz = rand() & 4095;
                quads->offsets[j].radius =
                    (quads->offsets[j].vy - quads->position.vy - 2048) >> 3;
            }
            quads->lifetime = 30;
            quads->age = 0;
            quads->motion = UpdateOutwardPaper;
        } else if (kind == PAPER_EFFECT_RISING) {
            for (j = 0; j < 8; j++) {
                quads->offsets[j].vy = -(rand() & 2047) + 512;
                quads->rotation[j].vx = rand() & 4095;
                quads->rotation[j].vy = rand() & 4095;
                quads->rotation[j].vz = rand() & 4095;
                quads->offsets[j].radius =
                    (quads->offsets[j].vy - quads->position.vy - 2048) >> 3;
            }
            quads->motion = UpdateRisingPaper;
            quads->age = 0;
            quads->lifetime = 120;
        } else if (kind == PAPER_EFFECT_BURST) {
            position = GetModelWorldPoint(&actor->model->parts[2].coord, 0);
            quads->position = *position;
            for (j = 0; j < 8; j++) {
                quads->velocity[j].vy = -(rand() & 63) - 48;
                quads->rotation[j].vy = rand() & 4095;
                /* Both calls are present in the original burst initializer. */
                quads->rotation[j].vy = rand() & 4095;
                quads->velocity[j].vx = ((rand() & 63) - quads->velocity[j].vy) >> 3;
                quads->rotation[j].vx = rand() & 4095;
                quads->rotation[j].vz = rand() & 4095;
            }
            quads->age = -30;
            quads->lifetime = 36;
            quads->motion = UpdateBurstPaper;
        } else {
            position = GetModelWorldPoint(&actor->model->parts[2].coord, 0);
            quads->position = *position;
            for (j = 0; j < 8; j++) {
                quads->velocity[j].vy = -(rand() & 63) - 48;
                quads->rotation[j].vy = rand() & 4095;
                GetMoveVector(&velocity, ((rand() & 31) - quads->velocity[j].vy) >> 3,
                              0, quads->rotation[j].vy);
                quads->velocity[j].vx = velocity.vx >> 12;
                quads->velocity[j].vz = velocity.vz >> 12;
                quads->rotation[j].vx = rand() & 4095;
                quads->rotation[j].vz = rand() & 4095;
            }
            quads->age = -30;
            quads->lifetime = 80;
            quads->motion = UpdateScatteredPaper;
        }
    }
}
