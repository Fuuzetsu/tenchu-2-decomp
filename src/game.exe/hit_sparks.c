#include "effect.h"

void SpawnHitSparks(VECTOR *position, int impact)
{
    SpriteEffect *sprites = CreateSpriteEffect();

    sprites->parent = 0;
    sprites->position = *(EffectPosition *)position;
    sprites->velocity.vx = 0;
    sprites->velocity.vy = 0;
    sprites->velocity.vz = 0;
    sprites->gravity = 0;
    if (impact == HIT_SPARK_IMPACT)
    {
        sprites->size[0][0] = 2048;
        sprites->size[0][1] = 2048;
        sprites->size[1][0] = 512;
        sprites->size[1][1] = 512;
        sprites->frames[0] = &HitSparkSprite;
    }
    else if (impact == HIT_SPARK_WEAPON)
    {
        sprites->size[0][0] = 1536;
        sprites->size[0][1] = 1536;
        sprites->size[1][0] = 256;
        sprites->size[1][1] = 256;
        sprites->frames[0] = &WeaponSparkSprite;
    }
    sprites->frame_count = 1;
    sprites->count = 1;
    sprites->lifetime = 4;
    sprites->color[0] = 128;
    sprites->color[1] = 128;
    sprites->color[2] = 128;
    sprites->color_step.vx = 0;
    sprites->color_step.vy = 0;
    sprites->color_step.vz = 0;
    sprites->spin = 0;
}
