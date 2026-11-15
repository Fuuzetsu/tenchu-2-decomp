#include "effect.h"
#include "model_draw.h"

void *memset(void *target, int value, unsigned int bytes);

void DrawSpriteEffect(Effect *effect)
{
    SpriteEffect *sprites = (SpriteEffect *)effect->data;
    ModelPart part;
    GsSPRITE *sprite;
    int i, fraction, depth, scale;
    short lifetime;

    if (sprites->motion)
        sprites->motion(sprites);
    else
    {
        memset(&part, 0, sizeof(part));
        part.coord.super = sprites->parent;
        if (sprites->lifetime > 0)
        {
            for (i = 0; i < sprites->count; i++)
                sprites->age[i]++;
            lifetime = sprites->lifetime;
        }
        else
            lifetime = 32;
        for (i = 0; i < sprites->count; i++)
        {
            sprite = sprites->frames[sprites->frame[i]];
            if (sprites->age[i] >= 0 && sprites->age[i] < lifetime)
            {
                fraction = (sprites->age[i] << 12) / lifetime;
                sprite->r = ClampInt(0, 255, sprites->color[0] + sprites->color_step.vx * sprites->age[i]);
                sprite->g = ClampInt(0, 255, sprites->color[1] + sprites->color_step.vy * sprites->age[i]);
                sprite->b = ClampInt(0, 255, sprites->color[2] + sprites->color_step.vz * sprites->age[i]);
                part.coord.coord.t[0] = sprites->position.vx + sprites->offsets[i].vx;
                part.coord.coord.t[1] = sprites->position.vy + sprites->offsets[i].vy;
                part.coord.coord.t[2] = sprites->position.vz + sprites->offsets[i].vz;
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
                    DrawSprite(sprite, depth);
                    if (sprites->clocks[i]++ >= sprites->parameters.durations[sprites->frame[i]])
                    {
                        sprites->frame[i] = (sprites->frame[i] + 1) % sprites->frame_count;
                        sprites->clocks[i] = 0;
                    }
                }
            }
        }
        sprites->position.vx += sprites->velocity.vx;
        sprites->position.vy += sprites->velocity.vy;
        sprites->position.vz += sprites->velocity.vz;
        sprites->velocity.vy += sprites->gravity;
    }
    if (sprites->lifetime >= 0 && sprites->age[sprites->count - 1] >= sprites->lifetime)
        RemoveEffect(effect);
}
