#include "effect.h"
#include "model_draw.h"

int abs(int value);
void *memcpy(void *target, const void *source, unsigned int bytes);
void *memset(void *target, int value, unsigned int bytes);

#define DRAW_QUADRANT(quad, corners, depth) \
    depth = RotTransPers(&corners[3], (long *)&quad.x3, 0, 0) >> 2; \
    if (depth != 0 && depth <= ModelDepthLimit && \
        abs(quad.x3) <= 192 && abs(quad.y3) <= 152) \
    { \
        depth += RotTransPers3(&corners[2], &corners[1], &corners[0], \
                              (long *)&quad.x2, (long *)&quad.x1, \
                              (long *)&quad.x0, 0, 0) >> 2; \
        DrawFlatTexturedQuad(&quad, depth >> 1, 1); \
    }

void DrawWaterRipple(Effect *effect)
{
    SurfaceEffect *ripple = (SurfaceEffect *)effect->data;
    ModelPart part;
    POLY_FT4 quad;
    SVECTOR corners[4];
    int radius, depth;
    unsigned char shade;

    if (ripple->age[0]++ >= 0 && ripple->age[0] < ripple->lifetime)
    {
        radius = ripple->radial.speed * ripple->age[0];
        memcpy(&quad, &WaterRippleQuad, sizeof(quad));
        shade = 64 - (unsigned char)ripple->age[0] * 2;
        setRGB0(&quad, shade, shade, shade);
        /* Retail also clears this unused model-part temporary. */
        memset(&part, 0, sizeof(part));
        SetEffectTransform(&ripple->position[0], ripple->parent);

        corners[0].vx = corners[2].vx = -radius;
        corners[1].vx = corners[3].vx = 0;
        corners[0].vz = corners[1].vz = -radius;
        corners[2].vz = corners[3].vz = 0;
        corners[0].vy = corners[2].vy = -ripple->rise_x[0] * radius / ripple->width[0];
        corners[1].vy = corners[3].vy = 0;
        corners[0].vy += -ripple->rise_z[0] * radius / ripple->depth[0];
        corners[1].vy += -ripple->rise_z[0] * radius / ripple->depth[0];
        DRAW_QUADRANT(quad, corners, depth);

        corners[0].vx = corners[2].vx = radius;
        corners[0].vy = corners[2].vy = ripple->rise_x[0] * radius / ripple->width[0];
        corners[0].vy += -ripple->rise_z[0] * radius / ripple->depth[0];
        DRAW_QUADRANT(quad, corners, depth);

        corners[0].vz = corners[1].vz = radius;
        corners[0].vy = ripple->rise_x[0] * radius / ripple->width[0];
        corners[1].vy = 0;
        corners[0].vy += ripple->rise_z[0] * radius / ripple->depth[0];
        corners[1].vy += ripple->rise_z[0] * radius / ripple->depth[0];
        DRAW_QUADRANT(quad, corners, depth);

        corners[0].vx = corners[2].vx = -radius;
        corners[0].vy = corners[2].vy = -ripple->rise_x[0] * radius / ripple->width[0];
        corners[0].vy += ripple->rise_z[0] * radius / ripple->depth[0];
        DRAW_QUADRANT(quad, corners, depth);
    }
    else if (ripple->age[0] >= ripple->lifetime)
        RemoveEffect(effect);
}
