#include "effect.h"

int rand(void);

void SpawnDispersingSmoke(VECTOR *position, VECTOR *velocity, int kind)
{
    SpriteEffect *sprites = CreateSpriteEffect();
    int i;

    sprites->parent = 0;
    sprites->position = *(EffectPosition *)position;
    sprites->velocity.vx = velocity->vx;
    sprites->velocity.vy = velocity->vy;
    sprites->velocity.vz = velocity->vz;
    sprites->gravity = 0;
    sprites->size[0][0] = 512;
    sprites->size[0][1] = 512;
    sprites->size[1][0] = 4608;
    sprites->size[1][1] = 4608;
    if (kind == DISPERSING_SMOKE_PUFF)
    {
        sprites->frames[0] = &SmokePuffSprite;
        sprites->count = 1;
    }
    else
    {
        sprites->frames[0] = &SmokeSprite;
        sprites->count = 8;
    }
    sprites->frame_count = 1;
    sprites->lifetime = 64;
    if (kind == DISPERSING_SMOKE_RED)
    {
        sprites->color[0] = 64;
        sprites->color[1] = 48;
        sprites->color[2] = 48;
    }
    else if (kind == DISPERSING_SMOKE_GREEN)
    {
        sprites->color[0] = 48;
        sprites->color[1] = 64;
        sprites->color[2] = 48;
    }
    else
    {
        sprites->color[0] = 64;
        sprites->color[1] = 64;
        sprites->color[2] = 64;
    }
    sprites->color_step.vx = -1;
    sprites->color_step.vy = -1;
    sprites->color_step.vz = -1;
    sprites->spin = 0;
    for (i = 0; i < 8; i++)
    {
        sprites->age[i] = -i * 4;
        sprites->offsets[i].vx = (rand() & 255) - 127;
        sprites->offsets[i].vy = (rand() & 255) - 127;
        sprites->offsets[i].vz = (rand() & 255) - 127;
    }
    sprites->motion = DrawDispersingSpriteEffect;
}
