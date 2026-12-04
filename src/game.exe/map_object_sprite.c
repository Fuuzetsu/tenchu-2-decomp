#include "map_object.h"
#include "model_draw.h"

void *memset(void *destination, int value, unsigned int size);

void DrawMapObjectSprite(VECTOR *position, short *phase)
{
    GsSPRITE sprite;
    ModelPart part;
    int scale, depth;

    *phase = (*phase + 1) & 7;
    scale = (*phase << 7) + 1152;
    memset(&part, 0, sizeof(part));
    sprite = MapObjectPulseSprite;
    setVector((VECTOR *)part.coord.coord.t, position->vx, position->vy, position->vz);
    UpdateModelPart(&part);
    depth = ProjectModelPoint(&part.coord, (long *)&sprite.x);
    if (depth > 0) {
        sprite.scalex = scale * 7200 / (depth * 4);
        sprite.scaley = scale * 3600 / (depth * 4);
        if (sprite.scalex < 0)
            sprite.scalex = 32767;
        if (sprite.scaley < 0)
            sprite.scaley = 32767;
        sprite.attribute = (sprite.attribute & 0xcfffffff) | 0x10000000;
        sprite.r = sprite.g = sprite.b = 192 - ((unsigned char)*phase + 1) * 16;
        DrawSprite(&sprite, depth);
    }
}
