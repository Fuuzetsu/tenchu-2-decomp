#include "effect.h"
#include "model_draw.h"

int abs(int value);

void DrawWorldLine(VECTOR *start, VECTOR *end, unsigned int color)
{
    SVECTOR origin, delta;
    LINE_G2 line;
    long repeated_origin;
    int depth;

    origin.vx = origin.vy = origin.vz = 0;
    delta.vx = end->vx - start->vx;
    delta.vy = end->vy - start->vy;
    delta.vz = end->vz - start->vz;
    *(unsigned int *)&line.r0 = color;
    *(unsigned int *)&line.r1 = color;
    SetEffectTransform(start, 0);
    /* The repeated origin supplies the final projection depth. Only the end
     * screen point gates drawing; nonzero negative depths are retained. */
    depth = RotTransPers3(&origin, &delta, &origin, (long *)&line.x0,
        (long *)&line.x1, &repeated_origin, 0, 0) >> 2;
    if (depth != 0 && depth <= ModelDepthLimit &&
        abs(line.x1) <= 192 && abs(line.y1) <= 152)
        DrawGouraudLine(&line, DRAW_BLEND_ENABLE | 1, depth);
}
