#include "effect.h"
#include "model_draw.h"

int abs(int value);
void *memcpy(void *target, const void *source, unsigned int bytes);

void DrawWallBlood(SurfaceEffect *blood, int index)
{
    POLY_FT4 quad;
    SVECTOR corners[4];
    long projection, flags;
    int depth, fade;

    blood->slide[index]++;
    memcpy(&quad, &WallBloodQuad, sizeof(quad));
    SetEffectTransform(&blood->position[index], blood->parent);
    if (blood->width[index] != 0)
    {
        corners[0].vz = corners[1].vz = corners[2].vz = corners[3].vz = 0;
        corners[0].vx = corners[2].vx = -blood->radial.radius[index];
        corners[1].vx = corners[3].vx = blood->radial.radius[index];
    }
    else
    {
        corners[0].vx = corners[1].vx = corners[2].vx = corners[3].vx = 0;
        corners[0].vz = corners[2].vz = -blood->radial.radius[index];
        corners[1].vz = corners[3].vz = blood->radial.radius[index];
    }
    corners[0].vy = corners[1].vy = -blood->radial.radius[index] + (unsigned short)blood->slide[index] * 4;
    corners[2].vy = corners[3].vy = blood->radial.radius[index] + (unsigned short)blood->slide[index] * 16;
    if (corners[0].vy > blood->position[index].pad - blood->position[index].vy + 100)
        corners[0].vy = corners[1].vy = blood->position[index].pad - blood->position[index].vy + 100;
    if (corners[2].vy > blood->position[index].pad - blood->position[index].vy + 100)
        corners[2].vy = corners[3].vy = blood->position[index].pad - blood->position[index].vy + 100;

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
        else
            DrawFlatTexturedQuad(&quad, depth >> 1, 0);
    }
}
