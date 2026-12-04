#include "map_object.h"
#include "model_draw.h"

void *memset(void *destination, int value, unsigned int size);

void DrawMapObjectAnimation(VECTOR *position, short *phase, int kind)
{
    GsSPRITE sprite;
    ModelPart part;
    short frame;
    int scale, depth;

    *phase = (*phase + 1) & 63;
    memset(&part, 0, sizeof(part));
    if (kind == MAP_DECOR_RISING_ANIMATION) {
        scale = (*phase << 7) + 1024;
        frame = *phase >> 3;
        sprite = MapObjectEffectSprites[(short)(frame % 3)];
        sprite.r = sprite.g = sprite.b = 240 - (unsigned char)*phase * 2;
        part.coord.coord.t[1] = position->vy - sprite.h * scale / 256 - *phase * 16;
    } else {
        scale = (*phase << 4) + 3082;
        frame = *phase >> 2;
        sprite = MapObjectFadingSprites[(short)(frame % 3)];
        sprite.r = sprite.g = sprite.b = 128 - (unsigned char)*phase * 2;
        part.coord.coord.t[1] = position->vy - sprite.h * scale / 256;
    }
    part.coord.coord.t[0] = position->vx;
    part.coord.coord.t[2] = position->vz;
    UpdateModelPart(&part);
    depth = ProjectModelPoint(&part.coord, (long *)&sprite.x);
    if (depth > 0) {
        sprite.scaley = sprite.scalex = scale * 3600 / (depth * 4);
        if (sprite.scalex < 0)
            sprite.scalex = 32767;
        if (sprite.scaley < 0)
            sprite.scaley = 32767;
        sprite.rotate = *phase << 8;
        DrawSprite(&sprite, depth);
    }
}
