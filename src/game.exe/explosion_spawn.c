#include "actor_control.h"

int rand(void);

void SpawnExplosion(VECTOR *position, int kind)
{
    SpriteEffect *sprites;
    int count = 1;
    int i, j;

    if (kind == EXPLOSION_LARGE)
        count = 4;
    for (i = 0; i < count; i++)
    {
        sprites = CreateSpriteEffect();
        sprites->parent = 0;
        sprites->position = *(EffectPosition *)position;
        sprites->velocity.vx = 0;
        sprites->velocity.vy = 0;
        sprites->velocity.vz = 0;
        sprites->gravity = 0;
        sprites->size[0][0] = 3072;
        sprites->size[0][1] = 3072;
        sprites->size[1][0] = 1024;
        sprites->size[1][1] = 1024;
        sprites->frames[0] = &ExplosionSprites[0];
        sprites->frames[1] = &ExplosionSprites[1];
        sprites->frames[2] = &ExplosionSprites[2];
        sprites->frames[3] = &ExplosionSprites[3];
        sprites->frames[4] = &ExplosionSprites[4];
        sprites->parameters.durations[0] = 2;
        sprites->parameters.durations[1] = 2;
        sprites->parameters.durations[2] = 2;
        sprites->parameters.durations[3] = 3;
        sprites->parameters.durations[4] = 4;
        sprites->frame_count = EFFECT_EXPLOSION_FRAME_COUNT;
        sprites->count = 6;
        sprites->lifetime = 12;
        sprites->color[0] = 128;
        sprites->color[1] = 128;
        sprites->color[2] = 128;
        sprites->color_step.vx = 0;
        sprites->color_step.vy = 0;
        sprites->color_step.vz = 0;
        sprites->spin = 0;
        if (kind == EXPLOSION_LARGE)
        {
            for (j = 0; j < 6; j++)
            {
                sprites->age[j] = -((j >> 1) + i * 4);
                sprites->offsets[j].vy = -(rand() & 2047);
                sprites->offsets[j].vx = (rand() & 2047) - 1024;
                sprites->offsets[j].vz = (rand() & 2047) - 1024;
            }
        }
        else
        {
            for (j = 0; j < 6; j++)
            {
                sprites->age[j] = -((j >> 1) + i * 4);
                sprites->offsets[j].vy = -(rand() & 1023);
                sprites->offsets[j].vx = (rand() & 1023) - 512;
                sprites->offsets[j].vz = (rand() & 1023) - 512;
            }
        }
    }
    count = 4;
    if (kind == EXPLOSION_LARGE)
        count = 8;
    sprites = CreateSpriteEffect();
    sprites->parent = 0;
    sprites->position = *(EffectPosition *)position;
    sprites->velocity.vx = 0;
    sprites->velocity.vy = -60;
    sprites->velocity.vz = 0;
    sprites->gravity = 0;
    sprites->size[0][0] = 1024;
    sprites->size[0][1] = 1024;
    sprites->size[1][0] = 3072;
    sprites->size[1][1] = 3072;
    sprites->frames[0] = &SmokePuffSprite;
    sprites->frame_count = 1;
    sprites->count = count;
    sprites->lifetime = 32;
    sprites->color[0] = 128;
    sprites->color[1] = 128;
    sprites->color[2] = 128;
    sprites->color_step.vx = -4;
    sprites->color_step.vy = -4;
    sprites->color_step.vz = -4;
    sprites->spin = 0;
    if (kind == EXPLOSION_LARGE)
    {
        for (j = 0; j < count; j++)
        {
            sprites->age[j] = -4 - j * 2;
            sprites->offsets[j].vy = -(rand() & 1023);
            sprites->offsets[j].vx = (rand() & 2047) - 1024;
            sprites->offsets[j].vz = (rand() & 2047) - 1024;
        }
    }
    else
    {
        for (j = 0; j < count; j++)
        {
            sprites->age[j] = -4 - j * 2;
            sprites->offsets[j].vy = -(rand() & 1023);
            sprites->offsets[j].vx = (rand() & 1023) - 512;
            sprites->offsets[j].vz = (rand() & 1023) - 512;
        }
    }
    if (kind == EXPLOSION_LARGE)
    {
        sprites = CreateSpriteEffect();
        sprites->parent = 0;
        sprites->position = *(EffectPosition *)position;
        sprites->velocity.vx = 0;
        sprites->velocity.vy = -20;
        sprites->velocity.vz = 0;
        sprites->gravity = 0;
        sprites->size[0][0] = 6144;
        sprites->size[0][1] = 6144;
        sprites->size[1][0] = 128;
        sprites->size[1][1] = 128;
        sprites->frames[0] = &EmberSprite;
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
            sprites->age[j] = -4;
            GetMoveSpeed(&sprites->offsets[j], 511, 0, j * 512);
            sprites->offsets[j].vy = 0;
        }
        sprites->motion = DrawEmberSpriteEffect;
    }
    if (kind != EXPLOSION_SMALL_SILENT)
        PlayActorSound(position, ACTOR_SOUND_BLAST);
}
