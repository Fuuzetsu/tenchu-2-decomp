#include "effect.h"
#include "model_draw.h"

void *memcpy(void *target, const void *source, unsigned int bytes);
void *memset(void *target, int value, unsigned int bytes);

void DrawSubmergedBlood(SurfaceEffect *blood, int index)
{
    ModelPart part;
    GsSPRITE sprite;
    VECTOR *position = &blood->position[index];
    int depth, fade;

    memcpy(&sprite, &SubmergedBloodSprite, sizeof(sprite));
    memset(&part, 0, sizeof(part));
    part.coord.super = blood->parent;
    part.coord.coord.t[0] = position->vx += blood->velocity[index].vx >> 1;
    part.coord.coord.t[1] = position->vy;
    part.coord.coord.t[2] = position->vz += blood->velocity[index].vz >> 1;
    UpdateModelPart(&part);
    depth = ProjectModelPoint(&part.coord, (long *)&sprite.x);
    if (depth > 0)
    {
        sprite.scalex = blood->radial.radius[index] * 9600 / (depth * 4);
        sprite.scaley = blood->radial.radius[index] * 9600 / (depth * 4);
        fade = (blood->lifetime - blood->age[index]) * 2;
        if (fade < 128)
        {
            sprite.r = sprite.g = sprite.b = fade;
            DrawSprite(&sprite, depth);
            sprite.attribute = (sprite.attribute & 0xcfffffff) | 0x20000000;
            sprite.cx = BloodMaskX;
            sprite.cy = BloodMaskY;
            DrawSprite(&sprite, depth);
        }
    }
    blood->radial.radius[index] += 30;
}
