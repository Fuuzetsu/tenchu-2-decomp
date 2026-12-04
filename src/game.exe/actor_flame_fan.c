#include "actor_damage.h"

enum {
    FLAME_FAN_ORIGIN_PART = 11,
    FLAME_FAN_COUNT = 8,
    FLAME_FAN_LIFETIME = 8,
    FLAME_FAN_SPEED = 1500,
    FLAME_FAN_ANGLE_STEP_DEGREES = 10,
    FLAME_FAN_ANGLE_OFFSET = 284
};

void SpawnActorFlameFan(Actor *actor)
{
    SpriteEffect *sprites;
    int i;

    sprites = CreateSpriteEffect();

    sprites->parent = 0;
    sprites->position = *(EffectPosition *)GetModelWorldPoint(
        &actor->model->parts[FLAME_FAN_ORIGIN_PART].coord, 0);
    sprites->velocity.vx = 0;
    sprites->velocity.vy = 0;
    sprites->velocity.vz = 0;
    sprites->gravity = 0;
    sprites->size[0][0] = 1024;
    sprites->size[0][1] = 1024;
    sprites->size[1][0] = 2048;
    sprites->size[1][1] = 2048;
    sprites->frames[0] = &FlameSprites[0];
    sprites->frames[1] = &FlameSprites[1];
    sprites->frames[2] = &FlameSprites[2];
    sprites->frames[3] = &FlameSprites[3];
    sprites->frame_count = 4;
    sprites->count = FLAME_FAN_COUNT;
    sprites->lifetime = FLAME_FAN_LIFETIME;
    sprites->color[0] = 128;
    sprites->color[1] = 128;
    sprites->color[2] = 128;
    sprites->color_step.vx = 0;
    sprites->color_step.vy = 0;
    sprites->color_step.vz = 0;
    sprites->spin = 0;
    for (i = 0; i < FLAME_FAN_COUNT; i++)
    {
        sprites->age[i] = -i;
        GetMoveSpeed(&sprites->offsets[i], FLAME_FAN_SPEED, 0,
                     actor->rotation->vy +
                     (short)(i * FLAME_FAN_ANGLE_STEP_DEGREES * 4096 / 360 - FLAME_FAN_ANGLE_OFFSET));
        sprites->offsets[i].vy = 0;
    }
}
