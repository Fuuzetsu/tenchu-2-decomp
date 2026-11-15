#include "effect.h"
#include "model_draw.h"

int abs(int value);
void *memcpy(void *target, const void *source, unsigned int bytes);

void DrawWaterBlood(SurfaceEffect *blood, int index)
{
    POLY_FT4 quad;
    SVECTOR corners[4];
    long projection, flags;
    int depth, fade;

    memcpy(&quad, &SurfaceBloodQuad, sizeof(quad));
    SetEffectTransform(&blood->position[index], blood->parent);
    corners[0].vx = corners[2].vx = -blood->radial.radius[index];
    corners[1].vx = corners[3].vx = blood->radial.radius[index];
    corners[0].vz = corners[1].vz = -blood->radial.radius[index];
    corners[2].vz = corners[3].vz = blood->radial.radius[index];
    corners[0].vy = corners[2].vy = -blood->rise_x[index] * blood->radial.radius[index] / blood->width[index];
    corners[1].vy = corners[3].vy = blood->rise_x[index] * blood->radial.radius[index] / blood->width[index];
    corners[0].vy += -blood->rise_z[index] * blood->radial.radius[index] / blood->depth[index];
    corners[1].vy += -blood->rise_z[index] * blood->radial.radius[index] / blood->depth[index];
    corners[2].vy += blood->rise_z[index] * blood->radial.radius[index] / blood->depth[index];
    corners[3].vy += blood->rise_z[index] * blood->radial.radius[index] / blood->depth[index];
    blood->radial.radius[index] += 10;

    depth = RotTransPers(&corners[3], (long *)&quad.x3, &projection, &flags) >> 2;
    if (depth != 0 && depth <= ModelDepthLimit &&
        abs(quad.x3) <= 192 && abs(quad.y3) <= 152)
    {
        depth += RotTransPers3(&corners[0], &corners[1], &corners[2],
                              (long *)&quad.x0, (long *)&quad.x1,
                              (long *)&quad.x2, &projection, &flags) >> 2;
        fade = (blood->lifetime - blood->age[index]) * 2;
        if (fade < 128)
        {
            setRGB0(&quad, fade, fade, fade);
            DrawFlatTexturedQuad(&quad, depth >> 1, 1);
            quad.tpage = (quad.tpage & 0xff9f) | 0x40;
            quad.clut = BloodMaskClut;
            DrawFlatTexturedQuad(&quad, depth >> 1, 1);
        }
    }
}
