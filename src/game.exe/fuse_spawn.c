#include "effect.h"

int rand(void);

void SpawnFuseSparks(VECTOR *position)
{
    SVECTOR controls[4];
    PointEffect *points;
    int i;

    controls[0].vy = -40 - rand() % 20;
    controls[1].vy = -40 - rand() % 20;
    controls[2].vy = -40 - rand() % 20;
    controls[3].vy = -40 - rand() % 20;
    for (i = 0; i < 1; i++)
    {
        points = CreatePointEffect();
        points->parent = 0;
        controls[0].vx = controls[2].vx = 10;
        controls[0].vz = controls[1].vz = 10;
        controls[1].vx = controls[3].vx = -10;
        controls[2].vz = controls[3].vz = -10;
        InitPointBurst(points, position, controls, 2);
        points->age = -i * 4;
        points->lifetime = 24;
        points->color[0] = 128;
        points->color[1] = 128;
        points->color[2] = 96;
        points->color_step.vx = 0;
        points->color_step.vy = 0;
        points->color_step.vz = 0;
        points->blend = 1;
    }
}
