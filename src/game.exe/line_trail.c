#include "effect.h"

LineTrail *CreateLineTrail(void)
{
    Effect *effect = AllocateEffect();
    LineTrail *trail = (LineTrail *)effect->data;
    effect->kind = EFFECT_KIND_LINE_TRAIL;
    effect->handler = EFFECT_HANDLER_LINE_TRAIL;
    RegisterEffect(effect);
    return trail;
}

void DrawLineTrail(Effect *effect)
{
    LineTrail *trail = (LineTrail *)effect->data;
    LINE_G2 line;
    unsigned char red = trail->color[0];
    unsigned char green = trail->color[1];
    unsigned char blue = trail->color[2];
    int i;

    if (trail->count >= 2) {
        for (i = 0; i < trail->count - 1; i++) {
            setRGB0(&line, red, green, blue);
            red = ClampInt(0, 255, red + trail->color_step.vx);
            green = ClampInt(0, 255, green + trail->color_step.vy);
            blue = ClampInt(0, 255, blue + trail->color_step.vz);
            setRGB1(&line, red, green, blue);
            *(long *)&line.x0 = *(long *)&trail->points[i];
            *(long *)&line.x1 = *(long *)&trail->points[i + 1];
            DrawGouraudLine(&line, trail->blend, 1);
        }
    }
    if (trail->finished)
        RemoveEffect(effect);
}

short UpdateLineTrail(LineTrail *trail, ScreenPoint *point)
{
    if (!point)
        trail->finished = 1;
    else {
        /* Once saturated, the final slot is still written but remains undrawn. */
        trail->points[trail->count] = *point;
        if (trail->count < LINE_TRAIL_POINT_COUNT - 1)
            trail->count++;
    }
    return trail->count;
}
