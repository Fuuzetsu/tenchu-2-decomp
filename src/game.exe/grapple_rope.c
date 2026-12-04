#include "effect.h"
#include "item.h"
#include "model_draw.h"

void *memset(void *buffer, int value, unsigned int size);

void DrawGrappleRope(ItemObject *object)
{
    SVECTOR zero;
    int depth[2];
    LINE_G2 line;
    unsigned char red, green, blue;

    memset(&zero, 0, sizeof(zero));
    SetEffectTransform(GetModelWorldPoint(&PlayerActor->model->parts[11].coord, 0), 0);
    depth[0] = RotTransPers(&zero, (long *)&line.x0, 0, 0) >> 2;
    SetEffectTransform((VECTOR *)object->part.coord.coord.t, 0);
    depth[1] = RotTransPers(&zero, (long *)&line.x1, 0, 0) >> 2;
    red = ClampInt(0, 255, 224 - (depth[0] >> 2));
    green = ClampInt(0, 255, 192 - (depth[0] >> 2));
    blue = ClampInt(0, 255, 96 - (depth[0] >> 2));
    setRGB0(&line, red, green, blue);
    red = ClampInt(0, 255, 224 - (depth[1] >> 2));
    green = ClampInt(0, 255, 192 - (depth[1] >> 2));
    /* The hook endpoint blue component still uses the hand depth. */
    blue = ClampInt(0, 255, 96 - (depth[0] >> 2));
    setRGB1(&line, red, green, blue);
    DrawGouraudLine(&line, 0, depth[0] >> 2);
}

int UpdateGrappleTrail(GrappleScreenPoint *point)
{
    LINE_G2 line;
    int i;
    unsigned char red, green, blue;

    if (point) {
        /* The store precedes the cap check. The controller normally stops at
         * 63, but a direct call at count 64 still writes beyond this array. */
        GrapplePoints[GrapplePointCount] = *point;
        if (GrapplePointCount < GRAPPLE_TRAIL_CAPACITY)
            GrapplePointCount++;
    }
    red = ClampInt(0, 255, 224 - (GrapplePoints[0].depth >> 2));
    green = ClampInt(0, 255, 192 - (GrapplePoints[0].depth >> 2));
    blue = ClampInt(0, 255, 96 - (GrapplePoints[0].depth >> 2));
    setRGB0(&line, red, green, blue);
    for (i = 1; i < GrapplePointCount; i++) {
        red = ClampInt(0, 255, 224 - (GrapplePoints[i].depth >> 2));
        green = ClampInt(0, 255, 192 - (GrapplePoints[i].depth >> 2));
        blue = ClampInt(0, 255, 96 - (GrapplePoints[i].depth >> 2));
        setRGB1(&line, red, green, blue);
        *(long *)&line.x0 = *(long *)&GrapplePoints[i - 1];
        *(long *)&line.x1 = *(long *)&GrapplePoints[i];
        DrawGouraudLine(&line, 0, GrapplePoints[i - 1].depth);
        setRGB0(&line, red, green, blue);
    }
    return GrapplePointCount;
}
