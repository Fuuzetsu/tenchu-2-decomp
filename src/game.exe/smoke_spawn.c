#include "effect.h"

int rand(void);

void SpawnSmoke(VECTOR *position, int kind)
{
    SpriteEffect *sprites;
    int i;

    if (kind == SMOKE_DUST)
    {
        if (WeatherEnabled)
            return;
        sprites = CreateSpriteEffect();
        sprites->parent = 0;
        sprites->position = *(EffectPosition *)position;
        sprites->velocity.vx = 0;
        sprites->velocity.vy = 0;
        sprites->velocity.vz = 0;
        sprites->gravity = 0;
        sprites->frames[0] = &DustSprite;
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
        for (i = 0; i < 8; i++)
        {
            sprites->offsets[i].vy = 0;
            sprites->offsets[i].vx = (rand() & 511) - 256;
            sprites->offsets[i].vz = (rand() & 511) - 256;
            sprites->parameters.dust_sizes[i] = (rand() & 255) + 128;
        }
        sprites->motion = DrawDustSpriteEffect;
    }
    else if (kind == SMOKE_LARGE)
    {
        sprites = CreateSpriteEffect();
        sprites->parent = 0;
        sprites->position = *(EffectPosition *)position;
        sprites->velocity.vx = 0;
        sprites->velocity.vy = -40;
        sprites->velocity.vz = 0;
        sprites->gravity = 0;
        sprites->size[0][0] = 512;
        sprites->size[0][1] = 512;
        sprites->size[1][0] = 6144;
        sprites->size[1][1] = 6144;
        sprites->frames[0] = &SmokeSprite;
        sprites->frame_count = 1;
        sprites->count = 8;
        sprites->lifetime = 128;
        sprites->color[0] = 64;
        sprites->color[1] = 64;
        sprites->color[2] = 64;
        sprites->color_step.vx = -1;
        sprites->color_step.vy = -1;
        sprites->color_step.vz = -1;
        sprites->spin = 2;
        for (i = 0; i < 8; i++)
        {
            sprites->age[i] = -i * 8;
            GetMoveSpeed(&sprites->offsets[i], 127, 0, rand());
            sprites->offsets[i].vy = 0;
        }
        sprites->motion = DrawSmokeSpriteEffect;
    }
    else if (kind == SMOKE_FAST)
    {
        sprites = CreateSpriteEffect();
        sprites->parent = 0;
        sprites->position = *(EffectPosition *)position;
        sprites->velocity.vx = 0;
        sprites->velocity.vy = -100;
        sprites->velocity.vz = 0;
        sprites->gravity = 0;
        sprites->size[0][0] = 512;
        sprites->size[0][1] = 512;
        sprites->size[1][0] = 2048;
        sprites->size[1][1] = 2048;
        sprites->frames[0] = &SmallSmokeSprite;
        sprites->frame_count = 1;
        sprites->count = 8;
        sprites->lifetime = 12;
        sprites->color[0] = 64;
        sprites->color[1] = 64;
        sprites->color[2] = 64;
        sprites->color_step.vx = -4;
        sprites->color_step.vy = -4;
        sprites->color_step.vz = -4;
        sprites->spin = 0;
        for (i = 0; i < 8; i++)
        {
            sprites->age[i] = -i * 4;
            sprites->offsets[i].vy = 0;
            sprites->offsets[i].vx = (rand() & 63) - 32;
            sprites->offsets[i].vz = (rand() & 63) - 32;
        }
        sprites->motion = DrawSmokeSpriteEffect;
    }
    else if (kind == SMOKE_PUFF)
    {
        sprites = CreateSpriteEffect();
        sprites->parent = 0;
        sprites->position = *(EffectPosition *)position;
        sprites->velocity.vx = 0;
        sprites->velocity.vy = -60;
        sprites->velocity.vz = 0;
        sprites->gravity = 0;
        sprites->size[0][0] = 512;
        sprites->size[0][1] = 512;
        sprites->size[1][0] = 1024;
        sprites->size[1][1] = 1024;
        sprites->frames[0] = &SmokePuffSprite;
        sprites->frame_count = 1;
        sprites->count = 1;
        sprites->lifetime = 8;
        sprites->color[0] = 128;
        sprites->color[1] = 128;
        sprites->color[2] = 128;
        sprites->color_step.vx = -16;
        sprites->color_step.vy = -16;
        sprites->color_step.vz = -16;
        sprites->spin = 0;
        sprites->age[0] = 0;
        sprites->offsets[0].vy = 0;
        sprites->offsets[0].vx = 0;
        sprites->offsets[0].vz = 0;
    }
    else if (kind == SMOKE_LONG_PUFF)
    {
        sprites = CreateSpriteEffect();
        sprites->parent = 0;
        sprites->position = *(EffectPosition *)position;
        sprites->velocity.vx = 0;
        sprites->velocity.vy = -60;
        sprites->velocity.vz = 0;
        sprites->gravity = 0;
        sprites->size[0][0] = 512;
        sprites->size[0][1] = 512;
        sprites->size[1][0] = 1536;
        sprites->size[1][1] = 1536;
        sprites->frames[0] = &SmokePuffSprite;
        sprites->frame_count = 1;
        sprites->count = 1;
        sprites->lifetime = 32;
        sprites->color[0] = 128;
        sprites->color[1] = 128;
        sprites->color[2] = 128;
        sprites->color_step.vx = -4;
        sprites->color_step.vy = -4;
        sprites->color_step.vz = -4;
        sprites->spin = 0;
        sprites->age[0] = 0;
        sprites->offsets[0].vy = 0;
        sprites->offsets[0].vx = 0;
        sprites->offsets[0].vz = 0;
    }
}
