#include "model_draw.h"

int abs(int value);

int ProjectModelPoint(GsCOORDINATE2 *coordinate, long *screen)
{
    MATRIX matrix;
    short xy[2];
    int depth;

    GsGetLs(coordinate, &matrix);
    GsSetLsMatrix(&matrix);
    depth = RotTransPers(&ProjectionOrigin, (long *)xy, 0, 0) >> 2;
    if (depth == 0 || depth > ModelDepthLimit ||
        abs(xy[0]) > MODEL_OBJECT_CLIP_X || abs(xy[1]) > MODEL_OBJECT_CLIP_Y)
        return -1;
    if (screen)
        *screen = *(long *)xy;
    return depth;
}

int DrawProjectedSprite(GsCOORDINATE2 *coordinate, GsSPRITE *sprite)
{
    int depth;

    depth = ProjectModelPoint(coordinate, (long *)&sprite->x);
    if (depth < 0)
        return -1;
    sprite->scalex = sprite->scaley = 0x12c000 / (depth * 4);
    if (depth >= 300 || sprite->scalex > 4096)
        DrawSprite(sprite, (short)depth);
    return depth;
}
