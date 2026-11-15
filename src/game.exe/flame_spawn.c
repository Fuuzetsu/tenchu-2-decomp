#include "effect.h"

void SpawnFlame(VECTOR *position, int size, int lifetime)
{
    SpriteEffect *sprites = CreateSpriteEffect();

    sprites->parent = 0;
    sprites->position = *(EffectPosition *)position;
    sprites->velocity.vx = 0;
    sprites->velocity.vy = 0;
    sprites->velocity.vz = 0;
    sprites->gravity = 0;
    sprites->size[0][0] = size;
    sprites->size[0][1] = size;
    sprites->size[1][0] = size;
    sprites->size[1][1] = size;
    sprites->frames[0] = &FlameSprites[0];
    sprites->frames[1] = &FlameSprites[1];
    sprites->frames[2] = &FlameSprites[2];
    sprites->frames[3] = &FlameSprites[3];
    sprites->frame_count = 4;
    sprites->count = 1;
    sprites->age[0] = 0;
    sprites->lifetime = lifetime;
    sprites->color[0] = 128;
    sprites->color[1] = 128;
    sprites->color[2] = 128;
    sprites->spin = 0;
}
