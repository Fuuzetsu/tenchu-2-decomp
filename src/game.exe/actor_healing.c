#include "actor_damage.h"

int rand(void);

void SpawnActorHealing(Actor *actor, int mode)
{
    unsigned char parts[6] = {9, 10, 13, 3, 4, 7};
    SpriteEffect *sprites;
    PointEffect *points;
    int i, j;

    for (i = 0; i < 6; i++)
    {
        j = parts[i];
        if (j < actor->model->header->part_count)
        {
            sprites = CreateSpriteEffect();
            sprites->parent = &actor->model->parts[j].coord;
            sprites->velocity.vx = 0;
            sprites->velocity.vy = 0;
            sprites->velocity.vz = 0;
            sprites->gravity = 0;
            sprites->size[0][0] = 2048;
            sprites->size[0][1] = 512;
            sprites->size[1][0] = 2048;
            sprites->size[1][1] = 4096;
            sprites->frames[0] = &HealingSprite;
            sprites->frame_count = 1;
            sprites->count = 2;
            sprites->lifetime = 32;
            for (j = 1; j >= 0; j--)
                sprites->age[j] = -j * 16;
            sprites->spin = 0;
            sprites->motion = DrawHealingSpriteEffect;
            if (mode == HEALING_EFFECT_HEALTH)
            {
                sprites->color_step.vx = 2;
                sprites->color_step.vy = 0;
                sprites->color_step.vz = 16;
            }
            else if (mode == HEALING_EFFECT_ANTIDOTE)
            {
                sprites->color_step.vx = 2;
                sprites->color_step.vy = 16;
                sprites->color_step.vz = 0;
            }
            else
            {
                sprites->color_step.vx = 16;
                sprites->color_step.vy = 2;
                sprites->color_step.vz = 0;
            }
        }
    }
    points = CreateRectangleEffect();
    points->parent = &actor->model->parts[0].coord;
    for (i = 0; i < 12; i++)
    {
        points->velocity[i].vx = 0;
        points->velocity[i].vy = -20;
        points->velocity[i].vz = 0;
        points->points[i].vx = (rand() & 127) + 256;
        if (rand() & 1)
            points->points[i].vx = -points->points[i].vx;
        points->points[i].vy = rand() & 511;
        points->points[i].vz = (rand() & 127) + 256;
        if (rand() & 1)
            points->points[i].vz = -points->points[i].vz;
    }
    points->width = 2;
    points->height = 2;
    points->gravity = 0;
    points->lifetime = 32;
    if (mode == HEALING_EFFECT_HEALTH)
    {
        points->color[0] = 96;
        points->color[1] = 96;
        points->color[2] = 128;
    }
    else if (mode == HEALING_EFFECT_ANTIDOTE)
    {
        points->color[0] = 96;
        points->color[1] = 128;
        points->color[2] = 96;
    }
    else
    {
        points->color[0] = 128;
        points->color[1] = 96;
        points->color[2] = 96;
    }
    points->blend = 1;
}
