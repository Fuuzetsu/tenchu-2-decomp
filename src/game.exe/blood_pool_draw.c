#include "effect.h"
#include "model_draw.h"

int abs(int value);
void *memcpy(void *target, const void *source, unsigned int bytes);

void DrawBloodPool(Effect *effect)
{
    SurfaceEffect *pool = (SurfaceEffect *)effect->data;
    POLY_FT4 quad;
    SVECTOR corners[4];
    int radius, depth, fade;

    if (pool->age[0]++ < pool->lifetime)
    {
        if (pool->age[0] < 40)
            radius = (pool->age[0] + 20) * 10;
        else
            radius = 600;
        memcpy(&quad, &BloodPoolQuad, sizeof(quad));
        SetEffectTransform(&pool->position[0], pool->parent);

        corners[0].vx = corners[2].vx = -radius;
        corners[1].vx = corners[3].vx = radius;
        corners[0].vz = corners[1].vz = -radius;
        corners[2].vz = corners[3].vz = radius;
        if (pool->width[0] == 0 || pool->depth[0] == 0)
        {
            corners[0].vy = corners[2].vy = 0;
            corners[1].vy = corners[3].vy = 0;
        }
        else
        {
            corners[0].vy = corners[2].vy = -pool->rise_x[0] * radius / pool->width[0];
            corners[1].vy = corners[3].vy = pool->rise_x[0] * radius / pool->width[0];
            corners[0].vy += -pool->rise_z[0] * radius / pool->depth[0];
            corners[1].vy += -pool->rise_z[0] * radius / pool->depth[0];
            corners[2].vy += pool->rise_z[0] * radius / pool->depth[0];
            corners[3].vy += pool->rise_z[0] * radius / pool->depth[0];
        }
        depth = RotTransPers(&corners[3], (long *)&quad.x3, 0, 0) >> 2;
        if (depth != 0 && depth <= ModelDepthLimit &&
            abs(quad.x3) <= 192 && abs(quad.y3) <= 152)
        {
            depth += RotTransPers3(&corners[2], &corners[1], &corners[0],
                                  (long *)&quad.x2, (long *)&quad.x1,
                                  (long *)&quad.x0, 0, 0) >> 2;
            fade = (pool->lifetime - pool->age[0]) * 2;
            if (fade < 128)
            {
                setRGB0(&quad, fade, fade, fade);
                DrawFlatTexturedQuad(&quad, depth >> 1, 1);
                quad.tpage = (quad.tpage & 0xff9f) | 0x40;
                quad.clut = BloodMaskClut;
                DrawFlatTexturedQuad(&quad, depth >> 1, 1);
            }
            else
                DrawFlatTexturedQuad(&quad, depth >> 1, 0);
        }
    }
    else
        RemoveEffect(effect);
}
