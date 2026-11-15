#include "actor_damage.h"

void SpawnActorBurn(Actor *actor, int parameters)
{
    unsigned char parts[14] = {14, 8, 13, 7, 12, 6, 0, 2, 9, 3, 10, 4, 11, 5};
    int interval = parameters & 65535;
    int duration = parameters >> 16;
    int i, part;
    SpriteEffect *sprites;

    for (i = 0; i < 14; i++)
    {
        part = parts[i];
        if (part < actor->model->header->part_count)
        {
            sprites = CreateSpriteEffect();
            sprites->parent = &actor->model->parts[part].coord;
            sprites->velocity.vx = 0;
            sprites->velocity.vy = 0;
            sprites->velocity.vz = 0;
            sprites->gravity = 0;
            sprites->size[0][0] = 1024;
            sprites->size[0][1] = 1024;
            sprites->size[1][0] = 1024;
            sprites->size[1][1] = 1024;
            sprites->frames[0] = &FlameSprites[0];
            sprites->frames[1] = &FlameSprites[1];
            sprites->frames[2] = &FlameSprites[2];
            sprites->frames[3] = &FlameSprites[3];
            sprites->frame_count = 4;
            sprites->count = 1;
            sprites->lifetime = duration;
            sprites->color[0] = 128;
            sprites->color[1] = 128;
            sprites->color[2] = 128;
            sprites->spin = 0;
            sprites->age[0] = (i >> 1) * interval;
            sprites->depth_offset = -16;
        }
    }
}
