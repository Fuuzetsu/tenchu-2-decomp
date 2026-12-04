#include "effect.h"

int rand(void);

void SpawnMovementTrail(VECTOR *position, SVECTOR *velocity, int kind)
{
    SpriteEffect *sprites;
    int i;

    if (kind == MOVEMENT_TRAIL_DUST && WeatherEnabled)
        return;
    sprites = CreateSpriteEffect();
    sprites->parent = 0;
    sprites->position = *(EffectPosition *)position;
    sprites->gravity = 0;
    if (kind == MOVEMENT_TRAIL_DUST)
    {
        sprites->velocity.vx = -velocity->vx >> 1;
        sprites->velocity.vy = 0;
        sprites->velocity.vz = -velocity->vz >> 1;
        sprites->frames[0] = &DustSprite;
        sprites->size[0][0] = 256;
        sprites->size[0][1] = 256;
        sprites->size[1][0] = 1024;
        sprites->size[1][1] = 1024;
        for (i = 0; i < 8; i++)
        {
            sprites->offsets[i].vy = 0;
            sprites->offsets[i].vx = (rand() & 511) - 256;
            sprites->offsets[i].vz = (rand() & 511) - 256;
            sprites->age[i] = -i;
        }
        sprites->count = 8;
    }
    else if (kind == MOVEMENT_TRAIL_SPLASH)
    {
        sprites->velocity.vx = -velocity->vx >> 1;
        sprites->velocity.vy = 0;
        sprites->velocity.vz = -velocity->vz >> 1;
        sprites->frames[0] = &WaterSplashSprite;
        sprites->size[0][0] = 256;
        sprites->size[0][1] = 256;
        sprites->size[1][0] = 1024;
        sprites->size[1][1] = 1024;
        for (i = 0; i < 8; i++)
        {
            sprites->offsets[i].vy = 0;
            sprites->offsets[i].vx = (rand() & 511) - 256;
            sprites->offsets[i].vz = (rand() & 511) - 256;
            sprites->age[i] = -i;
        }
        sprites->count = 8;
    }
    else
    {
        sprites->velocity.vx = 0;
        sprites->velocity.vy = -64;
        sprites->velocity.vz = 0;
        sprites->frames[0] = &BubbleSprite;
        sprites->size[0][0] = 64;
        sprites->size[0][1] = 64;
        sprites->size[1][0] = 256;
        sprites->size[1][1] = 256;
        sprites->count = 4;
        for (i = 0; i < 4; i++)
        {
            sprites->offsets[i].vy = -((3 - i) << 7);
            sprites->offsets[i].vx = (rand() & 255) - 128;
            sprites->offsets[i].vz = (rand() & 255) - 128;
            sprites->age[i] = -i * 2;
        }
    }
    sprites->frame_count = 1;
    sprites->lifetime = 16;
    sprites->color[0] = 128;
    sprites->color[1] = 128;
    sprites->color[2] = 128;
    sprites->color_step.vx = -8;
    sprites->color_step.vy = -8;
    sprites->color_step.vz = -8;
    sprites->spin = 0;
}
