#include "actor_damage.h"

void SpawnActorFlameFan(Actor *actor)
{
    SpriteEffect *sprites;
    int i;

    sprites = CreateSpriteEffect();

    sprites->parent = 0;
    sprites->position = *(EffectPosition *)GetModelWorldPoint(
        &actor->model->parts[11].coord, 0);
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
    sprites->count = 8;
    sprites->lifetime = 8;
    sprites->color[0] = 128;
    sprites->color[1] = 128;
    sprites->color[2] = 128;
    sprites->color_step.vx = 0;
    sprites->color_step.vy = 0;
    sprites->color_step.vz = 0;
    sprites->spin = 0;
    for (i = 0; i < 8; i++)
    {
        sprites->age[i] = -i;
        GetMoveSpeed(&sprites->offsets[i], 1500, 0,
                     actor->rotation->vy + (short)(i * 10 * 4096 / 360 - 284));
        sprites->offsets[i].vy = 0;
    }
}
