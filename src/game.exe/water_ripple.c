#include "effect.h"

void SpawnWaterRipple(VECTOR *position, int speed)
{
    SurfaceEffect *ripple = CreateWaterRipple();

    ripple->parent = 0;
    ripple->position[0] = *position;
    ripple->lifetime = 32;
    ripple->age[0] = 0;
    ripple->radial.speed = speed;
    ripple->width[0] = 1;
    ripple->depth[0] = 1;
}
