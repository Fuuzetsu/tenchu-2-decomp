#include "effect.h"
#include "model_draw.h"

void *memset(void *target, int value, unsigned int bytes);

void DrawDispersingSpriteEffect(void *payload)
{
    SpriteEffect *sprites = (SpriteEffect *)payload;
    ModelPart part;
    GsSPRITE *sprite;
    int i, fraction, depth, scale;

    memset(&part, 0, sizeof(part));
    part.coord.super = sprites->parent;
    for (i = 0; i < sprites->count; i++)
    {
        sprite = sprites->frames[sprites->frame[i]];
        if (sprites->age[i]++ >= 0 && sprites->age[i] < sprites->lifetime)
        {
            fraction = (sprites->age[i] << 12) / sprites->lifetime;
            sprite->r = ClampInt(0, 255, sprites->color[0] + ((sprites->color_step.vx * sprites->age[i]) >> 1));
            sprite->g = ClampInt(0, 255, sprites->color[1] + ((sprites->color_step.vx * sprites->age[i]) >> 1));
            sprite->b = ClampInt(0, 255, sprites->color[2] + ((sprites->color_step.vx * sprites->age[i]) >> 1));
            part.coord.coord.t[0] = sprites->position.vx +
                ((sprites->offsets[i].vx * sprites->age[i]) >> 2);
            part.coord.coord.t[1] = sprites->position.vy +
                ((sprites->offsets[i].vy * sprites->age[i]) >> 2);
            part.coord.coord.t[2] = sprites->position.vz +
                ((sprites->offsets[i].vz * sprites->age[i]) >> 2);
            UpdateModelPart(&part);
            depth = ProjectModelPoint(&part.coord, (long *)&sprite->x) + sprites->depth_offset;
            if (depth > 0)
            {
                scale = 4800 / (depth * 4);
                sprite->scalex = sprites->size[0][0] +
                    (((sprites->size[1][0] - sprites->size[0][0]) * fraction) >> 12);
                sprite->scaley = sprites->size[0][1] +
                    (((sprites->size[1][1] - sprites->size[0][1]) * fraction) >> 12);
                sprite->scalex *= scale;
                sprite->scaley *= scale;
                sprite->rotate = ((sprites->spin * sprites->age[i]) % 360) << 12;
                if (sprites->clocks[i]++ >= sprites->parameters.durations[sprites->frame[i]])
                {
                    sprites->frame[i] = (sprites->frame[i] + 1) % sprites->frame_count;
                    sprites->clocks[i] = 0;
                }
                DrawSprite(sprite, depth);
            }
        }
    }
    sprites->position.vx += sprites->velocity.vx;
    sprites->position.vy += sprites->velocity.vy;
    sprites->position.vz += sprites->velocity.vz;
}
