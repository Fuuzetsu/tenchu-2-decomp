#include "effect.h"
#include "model_draw.h"

int abs(int value);
void *memcpy(void *target, const void *source, unsigned int bytes);

void DrawGroundBlood(SurfaceEffect *blood, int index)
{
    POLY_FT4 quad;
    SVECTOR corners[4];
    long projection, flags;
    int a, b, c, d, depth, fade;

    memcpy(&quad, &SurfaceBloodQuad, sizeof(quad));
    SetEffectTransform(&blood->position[index], blood->parent);
    a = index & 3;
    b = (a + 1) & 3;
    c = (b + 1) & 3;
    d = (c + 1) & 3;
    corners[a].vx = corners[c].vx = -blood->radial.radius[index];
    corners[b].vx = corners[d].vx = blood->radial.radius[index];
    corners[a].vz = corners[b].vz = -blood->radial.radius[index];
    corners[c].vz = corners[d].vz = blood->radial.radius[index];
    corners[a].vy = corners[c].vy = -blood->rise_x[index] * blood->radial.radius[index] / blood->width[index];
    corners[b].vy = corners[d].vy = blood->rise_x[index] * blood->radial.radius[index] / blood->width[index];
    corners[a].vy += -blood->rise_z[index] * blood->radial.radius[index] / blood->depth[index];
    corners[b].vy += -blood->rise_z[index] * blood->radial.radius[index] / blood->depth[index];
    corners[c].vy += blood->rise_z[index] * blood->radial.radius[index] / blood->depth[index];
    corners[d].vy += blood->rise_z[index] * blood->radial.radius[index] / blood->depth[index];

    depth = RotTransPers(&corners[d], (long *)&quad.x3, &projection, &flags) >> 2;
    if (depth != 0 && depth <= ModelDepthLimit &&
        abs(quad.x3) <= 192 && abs(quad.y3) <= 152)
    {
        depth += RotTransPers3(&corners[a], &corners[b], &corners[c],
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
        else
            DrawFlatTexturedQuad(&quad, depth >> 1, 0);
    }
}
