#include "story_playback.h"
#include "effect.h"

void SpawnStoryActorFlames(StoryMotion *motion, int option)
{
    int part;
    SpriteEffect *sprites;

    for (part = 0; part < motion->visual.model->header->part_count; part++) {
        sprites = CreateSpriteEffect();
        sprites->parent = &motion->visual.model->parts[part].coord;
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
        sprites->age[0] = 0;
        sprites->lifetime = 120;
        sprites->color[0] = 128;
        sprites->color[1] = 128;
        sprites->color[2] = 128;
        sprites->spin = 0;
        sprites->depth_offset = -16;
    }
}
