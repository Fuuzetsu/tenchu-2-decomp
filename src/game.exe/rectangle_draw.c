#include "effect.h"
#include "model_draw.h"

void DrawRectangleEffect(Effect *effect)
{
    PointEffect *points = (PointEffect *)effect->data;
    TILE tile;
    long xy1, xy2, projection, flags;
    int i, depth;
    short *position, *velocity;

    if (points->age >= 0)
    {
        tile.r0 = ClampInt(0, 255, points->color[0] + points->color_step.vx * points->age);
        tile.g0 = ClampInt(0, 255, points->color[1] + points->color_step.vy * points->age);
        tile.b0 = ClampInt(0, 255, points->color[2] + points->color_step.vz * points->age);
        tile.w = points->width;
        tile.h = points->height;
        position = (short *)points->points;
        velocity = (short *)points->velocity;
        /* The fourth halfword of each SVECTOR is integrated too. */
        for (i = 0; i < 48; i++, position++, velocity++)
            *position += *velocity;
        SetEffectTransform(&points->position, points->parent);
        for (i = 0; i < 12; i += 3)
        {
            depth = RotTransPers3(&points->points[i], &points->points[i + 1],
                                 &points->points[i + 2], (long *)&tile.x0,
                                 &xy1, &xy2, &projection, &flags) >> 2;
            DrawRectangleTile(&tile, points->blend, depth);
            *(long *)&tile.x0 = xy1;
            DrawRectangleTile(&tile, points->blend, depth);
            *(long *)&tile.x0 = xy2;
            DrawRectangleTile(&tile, points->blend, depth);
            points->velocity[i].vy += points->gravity;
            points->velocity[i + 1].vy += points->gravity;
            points->velocity[i + 2].vy += points->gravity;
        }
    }
    if (points->age++ >= points->lifetime)
        RemoveEffect(effect);
}
