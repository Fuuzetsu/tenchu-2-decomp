#ifndef TENCHU2_MODEL_FRAGMENT_H
#define TENCHU2_MODEL_FRAGMENT_H

#include "effect.h"
#include "model.h"

enum { MODEL_FRAGMENT_COUNT = 64 };

typedef struct ModelFragment {
    int is_quad;
    MATRIX matrix;
    SVECTOR vertices[4];
    struct { short vx, vy, vz, spin; } velocity;
    union { POLY_GT3 triangle; POLY_GT4 quad; } polygon;
} ModelFragment;

typedef struct ModelFragments {
    short count, gravity;
    ModelFragment fragments[MODEL_FRAGMENT_COUNT];
} ModelFragments;

typedef struct FragmentEffect {
    int age;
    VECTOR velocity;
    ModelFragments *system;
} FragmentEffect;

FragmentEffect *CreateFragmentEffect(ModelInstance *model, VECTOR *bounds,
                                    VECTOR *velocity, short speed, short gravity);
void DrawFragmentEffect(Effect *effect);
ModelFragments *CreateModelFragments(ModelInstance *model, VECTOR *bounds,
                                    VECTOR *velocity, short speed, short gravity);
int DrawModelFragments(ModelFragments *system, VECTOR *velocity);

#endif
