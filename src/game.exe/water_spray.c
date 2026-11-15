#include "water_effect.h"

void SpawnWaterSpray(VECTOR *position, int size)
{
    PointEffect *points;
    int i, j;

    for (i = 0; i < 4; i++)
    {
        points = CreatePointEffect();
        points->parent = 0;
        points->position = *position;
        points->position.vy -= size >> 2;
        for (j = 0; j < 12; j++)
            InitWaterSprayParticle(points, j);
        points->gravity = 8;
        points->lifetime = 32;
        points->color[0] = 127;
        points->color[1] = 127;
        points->color[2] = 143;
        points->blend = 1;
        points->color_step.vx = 0;
        points->color_step.vy = 0;
        points->color_step.vz = 0;
    }
}
