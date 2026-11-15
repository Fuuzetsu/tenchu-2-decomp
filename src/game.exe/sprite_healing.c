#include "effect.h"
#include "model_draw.h"

void *memset(void *target, int value, unsigned int bytes);

void DrawHealingSpriteEffect(void *payload)
{
    SpriteEffect *sprites = (SpriteEffect *)payload;
    ModelPart part;
    GsSPRITE *sprite;
    int i, fraction, depth, scale, color;

    memset(&part, 0, sizeof(part));
    part.coord.super = sprites->parent;
    for (i = 0; i < sprites->count; i++)
    {
        sprite = sprites->frames[sprites->frame[i]];
        if (sprites->age[i]++ >= 0 && sprites->age[i] < sprites->lifetime)
        {
            fraction = (sprites->age[i] << 12) / sprites->lifetime;
            if (sprites->age[i] < (sprites->lifetime >> 1))
                color = sprites->color_step.vx * sprites->age[i];
            else
                color = 32 - sprites->color_step.vx *
                    (sprites->age[i] - (sprites->lifetime >> 1));
            sprite->r = color;
            sprite->g = color + sprites->color_step.vy;
            sprite->b = color + sprites->color_step.vz;
            part.coord.coord.t[0] = sprites->position.vx + sprites->offsets[i].vx;
            part.coord.coord.t[1] = sprites->position.vy + sprites->offsets[i].vy;
            part.coord.coord.t[2] = sprites->position.vz + sprites->offsets[i].vz;
            UpdateModelPart(&part);
            depth = ProjectModelPoint(&part.coord, (long *)&sprite->x) - 16;
            if (depth > 0)
            {
                scale = 4800 / (depth * 4);
                sprite->scalex = sprites->size[0][0] +
                    (((sprites->size[1][0] - sprites->size[0][0]) * fraction) >> 12);
                sprite->scaley = sprites->size[0][1] +
                    (((sprites->size[1][1] - sprites->size[0][1]) * fraction) >> 12);
                sprite->scalex *= scale;
                sprite->scaley *= scale;
                DrawSprite(sprite, depth);
                if (sprites->clocks[i]++ >= sprites->parameters.durations[sprites->frame[i]])
                {
                    sprites->frame[i] = (sprites->frame[i] + 1) % sprites->frame_count;
                    sprites->clocks[i] = 0;
                }
            }
        }
    }
}
