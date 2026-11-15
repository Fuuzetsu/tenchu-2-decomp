#include "effect.h"
#include "model_draw.h"

int abs(int value);

void DrawQuadEffect(Effect *effect)
{
    QuadEffect *quads = (QuadEffect *)effect->data;
    POLY_FT4 quad;
    VECTOR position;
    int i, depth;

    quad = *quads->quad;
    if (quads->motion)
        quads->motion(quads);
    if (quads->age++ >= 0 && quads->age < quads->lifetime) {
        for (i = 0; i < quads->count; i++) {
            position.vx = quads->position.vx + quads->offsets[i].vx;
            position.vy = quads->position.vy + quads->offsets[i].vy;
            position.vz = quads->position.vz + quads->offsets[i].vz;
            SetRotatedEffectTransform(&position, (SVECTOR *)&quads->rotation[i],
                                      quads->parent);
            depth = RotTransPers(&quads->corners[3], (long *)&quad.x3, 0, 0) >> 2;
            if (depth != 0 && depth <= ModelDepthLimit &&
                abs(quad.x3) <= 192 && abs(quad.y3) <= 152) {
                depth += RotTransPers3(&quads->corners[0], &quads->corners[1],
                    &quads->corners[2], (long *)&quad.x0, (long *)&quad.x1,
                    (long *)&quad.x2, 0, 0) >> 2;
                DrawFlatTexturedQuad(&quad, depth >> 1, quads->blend);
            }
        }
    }
    if (quads->age >= quads->lifetime)
        RemoveEffect(effect);
}
