#include "effect.h"
#include "model.h"

void *memset(void *destination, int value, unsigned int size);

ProjectedQuadEffect *CreateProjectedQuadEffect(void)
{
    Effect *effect = AllocateEffect();
    ProjectedQuadEffect *quad = (ProjectedQuadEffect *)effect->data;
    effect->kind = EFFECT_KIND_PROJECTED_QUAD;
    effect->handler = EFFECT_HANDLER_PROJECTED_QUAD;
    quad->parent = 0;
    RegisterEffect(effect);
    return quad;
}

void DrawProjectedQuadEffect(Effect *effect)
{
    ProjectedQuadEffect *quad = (ProjectedQuadEffect *)effect->data;
    SVECTOR origin;
    long screen[4];
    long perspective, flags;
    int i, depth = 0;

    memset(&origin, 0, sizeof(origin));
    for (i = 0; i < 4; i++) {
        SetEffectTransform(quad->points[i], quad->parent);
        depth += RotTransPers(&origin, &screen[i], &perspective, &flags);
    }
    *(long *)&quad->quad.x0 = screen[0];
    *(long *)&quad->quad.x1 = screen[1];
    *(long *)&quad->quad.x2 = screen[2];
    *(long *)&quad->quad.x3 = screen[3];
    DrawTexturedQuad(&quad->quad, depth >> 4, quad->blend);
}
