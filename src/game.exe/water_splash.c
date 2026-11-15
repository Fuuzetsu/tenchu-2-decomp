#include "water_effect.h"

void SpawnWaterSplash(VECTOR *position, int size)
{
    SpriteEffect *sprites = CreateSpriteEffect();
    PointEffect *points;
    SurfaceEffect *ripple;
    int i, j;

    sprites->parent = 0;
    sprites->position = *(EffectPosition *)position;
    sprites->velocity.vx = 0;
    sprites->velocity.vy = -20;
    sprites->velocity.vz = 0;
    sprites->gravity = 0;
    sprites->size[0][0] = size;
    sprites->size[0][1] = size;
    sprites->size[1][0] = size >> 4;
    sprites->size[1][1] = size >> 4;
    sprites->frames[0] = &WaterSplashSprite;
    sprites->frame_count = 1;
    sprites->count = 8;
    sprites->lifetime = 16;
    sprites->color[0] = 128;
    sprites->color[1] = 128;
    sprites->color[2] = 128;
    sprites->color_step.vx = -8;
    sprites->color_step.vy = -8;
    sprites->color_step.vz = -8;
    sprites->spin = 0;
    sprites->position.vy -= 60;
    for (j = 0; j < 8; j++)
    {
        sprites->age[j] = 0;
        GetMoveSpeed(&sprites->offsets[j], size >> 5, 0, j * 512);
        sprites->offsets[j].vy = 0;
    }
    sprites->motion = DrawEmberSpriteEffect;

    for (i = 0; i < 4; i++)
    {
        points = CreatePointEffect();
        points->parent = 0;
        points->position = *position;
        points->position.vy -= size >> 2;
        for (j = 0; j < 12; j++)
            InitWaterSprayParticle(points, j);
        points->gravity = 8;
        points->lifetime = 20;
        points->color[0] = 127;
        points->color[1] = 127;
        points->color[2] = 143;
        points->color_step.vx = 0;
        points->color_step.vy = 0;
        points->color_step.vz = 0;
        points->blend = 1;
        ripple = CreateWaterRipple();
        ripple->parent = 0;
        ripple->position[0].vx = position->vx + points->points[0].vx * 8;
        ripple->position[0].vy = position->vy;
        ripple->position[0].vz = position->vz + points->points[0].vz * 8;
        ripple->age[0] = i * -4 - 15;
        ripple->lifetime = 30;
        ripple->radial.speed = 20;
        ripple->width[0] = 1;
        ripple->depth[0] = 1;
    }
}
