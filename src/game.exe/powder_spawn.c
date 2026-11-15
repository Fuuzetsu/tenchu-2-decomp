#include "effect.h"

void *memcpy(void *dest, const void *source, unsigned int size);

void SpawnConfusionPowder(VECTOR *position, int yaw)
{
    VECTOR direction;
    SVECTOR velocity;
    int colors[5] = {0x202080, 0x2020d0, 0x2040d0, 0x2020d0, 0x202080};
    SpriteEffect *sprites;
    PointEffect *points;
    int i;

    sprites = CreateSpriteEffect();
    sprites->parent = 0;
    sprites->position = *(EffectPosition *)position;
    sprites->velocity.vx = 0;
    sprites->velocity.vy = 0;
    sprites->velocity.vz = 0;
    sprites->gravity = 0;
    sprites->size[0][0] = 256;
    sprites->size[0][1] = 256;
    sprites->size[1][0] = 1536;
    sprites->size[1][1] = 512;
    sprites->frames[0] = &SmokeSprite;
    sprites->frame_count = 1;
    sprites->count = 1;
    sprites->lifetime = 32;
    sprites->color[0] = 32;
    sprites->color[1] = 16;
    sprites->color[2] = 0;
    sprites->color_step.vx = -1;
    sprites->color_step.vy = -1;
    sprites->color_step.vz = 0;
    sprites->spin = 0;
    sprites->age[0] = -2;
    GetMoveVector(&direction, 1, 0, yaw);
    sprites->offsets[0].vx = direction.vx >> 6;
    sprites->offsets[0].vz = direction.vz >> 6;
    sprites->offsets[0].vy = 0;
    for (i = 0; i < 5; i++)
    {
        GetMoveVector(&direction, 1, 0, yaw + i * 96 - 192);
        velocity.vx = direction.vx >> 5;
        velocity.vy = direction.vy >> 5;
        velocity.vz = direction.vz >> 5;
        /* The burst also copies this local VECTOR's untouched fourth word. */
        direction.vx = position->vx;
        direction.vy = position->vy;
        direction.vz = position->vz;
        points = CreatePointEffect();
        points->parent = 0;
        InitDirectedPointBurst(points, &direction, &velocity, 8);
        points->age = -i * 2;
        points->lifetime = 12;
        memcpy(points->color, &colors[i], 4);
        points->color_step.vx = 0;
        points->color_step.vy = 0;
        points->color_step.vz = 0;
        points->blend = 5;
        points->gravity = 1;
    }
}
