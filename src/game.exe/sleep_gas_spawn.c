#include "effect.h"

void SpawnSleepGas(VECTOR *position, int first_phase)
{
    SpriteEffect *sprites;
    VECTOR direction;
    int i = 0;
    int phase = first_phase;

    sprites = CreateSpriteEffect();

    sprites->parent = 0;
    sprites->position = *(EffectPosition *)position;
    sprites->velocity.vx = 0;
    sprites->velocity.vy = 0;
    sprites->velocity.vz = 0;
    sprites->gravity = 0;
    sprites->size[0][0] = 512;
    sprites->size[0][1] = 512;
    sprites->size[1][0] = 4608;
    sprites->size[1][1] = 4608;
    sprites->frames[0] = &SmokeSprite;
    sprites->frame_count = 1;
    sprites->count = 8;
    sprites->lifetime = 64;
    sprites->color[0] = 64;
    sprites->color[1] = 64;
    sprites->color[2] = 64;
    sprites->color_step.vx = -1;
    sprites->color_step.vy = -1;
    sprites->color_step.vz = -1;
    sprites->spin = 0;
    sprites->position.vy -= 128;
    for (; i < 8; i++)
    {
        sprites->age[i] = -i * 2;
        /* Nine 1/64-turn steps, retaining the two wrapped shifts. */
        GetMoveVector(&direction, 1, 0, ((phase + i) << 9) + ((phase + i) << 6));
        sprites->offsets[i].vx = direction.vx >> 4;
        sprites->offsets[i].vy = 0;
        sprites->offsets[i].vz = direction.vz >> 4;
    }
    sprites->motion = DrawSleepGasSpriteEffect;
}
