#include "effect.h"

int rand(void);

PointEffect *SpawnDirectionalBlood(VECTOR *position, VECTOR *direction,
                           unsigned int color, short gravity)
{
    SVECTOR controls[4], normal;
    PointEffect *points;

    normal.vx = direction->vx;
    normal.vy = direction->vy;
    normal.vz = direction->vz;
    controls[0].vy = -20 - rand() % 20;
    controls[1].vy = -20 - rand() % 20;
    controls[2].vy = 40 - rand() % 20;
    controls[3].vy = 40 - rand() % 20;
    points = CreatePointEffect();
    points->parent = 0;
    controls[0].vx = controls[2].vx = (normal.vx + normal.vz * 2) >> 8;
    controls[0].vz = controls[2].vz = (normal.vz + normal.vx * 2) >> 8;
    controls[1].vx = controls[3].vx = (normal.vx - normal.vz * 2) >> 8;
    controls[1].vz = controls[3].vz = (normal.vz - normal.vx * 2) >> 8;
    InitPointBurst(points, position, controls, gravity);
    points->lifetime = 30;
    points->age = 0;
    *(unsigned int *)points->color = color;
    points->color_step.vx = 0;
    points->color_step.vy = 0;
    points->color_step.vz = 0;
    points->blend = 1;
    return points;
}
