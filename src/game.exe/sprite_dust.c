#include "effect.h"
#include "model_draw.h"

void *memset(void *target, int value, unsigned int bytes);

void DrawDustSpriteEffect(void *payload)
{
    SpriteEffect *sprites = (SpriteEffect *)payload;
    ModelPart part;
    GsSPRITE *sprite;
    int i, fraction, depth, scale;
    short size;

    memset(&part, 0, sizeof(part));
    part.coord.super = sprites->parent;
    for (i = 0; i < sprites->count; i++)
    {
        sprite = sprites->frames[0];
        if (sprites->age[i]++ >= 0 && sprites->age[i] < sprites->lifetime)
        {
            fraction = (sprites->age[i] << 12) / sprites->lifetime;
            sprite->r = ClampInt(0, 255, sprites->color[0] + sprites->color_step.vx * sprites->age[i]);
            sprite->g = sprite->r;
            sprite->b = sprite->r;
            part.coord.coord.t[0] = sprites->position.vx + sprites->offsets[i].vx +
                ((sprites->offsets[i].vx * sprites->age[i]) >> 3);
            part.coord.coord.t[1] = sprites->position.vy + sprites->offsets[i].vy;
            part.coord.coord.t[2] = sprites->position.vz + sprites->offsets[i].vz +
                ((sprites->offsets[i].vz * sprites->age[i]) >> 3);
            UpdateModelPart(&part);
            depth = ProjectModelPoint(&part.coord, (long *)&sprite->x);
            if (depth > 0)
            {
                scale = 4800 / (depth * 4);
                size = sprites->parameters.dust_sizes[i] + ((sprites->parameters.dust_sizes[i] * fraction) >> 12);
                sprite->scaley = sprite->scalex = size * scale;
                DrawSprite(sprite, depth);
            }
        }
    }
}
