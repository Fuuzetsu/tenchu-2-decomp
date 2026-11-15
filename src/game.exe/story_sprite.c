#include "model_draw.h"

void *memset(void *destination, int value, unsigned int size);

void DrawStorySprite(VECTOR *position, GsSPRITE *sprite)
{
    ModelPart part;
    int depth, scale_x, scale_y;
    short saved_x, saved_y;

    memset(&part, 0, sizeof(part));
    part.coord.coord.t[0] = position->vx;
    part.coord.coord.t[1] = position->vy;
    part.coord.coord.t[2] = position->vz;
    UpdateModelPart(&part);
    ModelDepthLimit += 300;
    depth = ProjectModelPoint(&part.coord, (long *)&sprite->x);
    ModelDepthLimit -= 300;
    if (depth > 0) {
        scale_x = ((sprite->scalex * 75) << 10) / (depth * 4);
        scale_y = ((sprite->scaley * 75) << 10) / (depth * 4);
        saved_x = sprite->scalex;
        saved_y = sprite->scaley;
        sprite->scalex = scale_x;
        sprite->scaley = scale_y;
        DrawSprite(sprite, (short)depth);
        sprite->scalex = saved_x;
        sprite->scaley = saved_y;
    }
}
