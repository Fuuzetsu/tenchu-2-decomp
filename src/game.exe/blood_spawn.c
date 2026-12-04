#include "effect.h"

int rand(void);

void SpawnBlood(VECTOR *position, short yaw, int speed, int gravity)
{
    SVECTOR controls[4];
    PointEffect *points;
    SurfaceEffect *blood;
    int half = speed >> 1;
    int i, j;

    controls[0].vy = -20;
    controls[1].vy = -20;
    controls[2].vy = 0;
    controls[3].vy = 0;
    for (i = 0; i < 3; i++)
    {
        points = CreatePointEffect();
        points->parent = 0;
        GetMoveSpeed(&controls[0], speed - rand() % half, 0, yaw - 64);
        GetMoveSpeed(&controls[1], speed - rand() % half, 0, yaw + 64);
        GetMoveSpeed(&controls[2], speed - rand() % half, 0, yaw - 64);
        GetMoveSpeed(&controls[3], speed - rand() % half, 0, yaw + 64);
        InitPointBurst(points, position, controls, (short)(gravity >> 1));
        points->age = i * -4;
        points->lifetime = 24;
        points->color[0] = 128;
        points->color[1] = 0;
        points->color[2] = 0;
        points->color_step.vx = 0;
        points->color_step.vy = 0;
        points->color_step.vz = 0;
        points->blend = 0;
    }
    BloodBurstPhase = (BloodBurstPhase + 1) & 1;
    blood = CreateBloodEffect();
    blood->parent = 0;
    GetMoveSpeed(&blood->velocity[0], speed + (unsigned short)BloodBurstPhase * 32 - rand() % half, 0, yaw - 160);
    GetMoveSpeed(&blood->velocity[1], speed + (unsigned short)BloodBurstPhase * 32 - rand() % half, 0, yaw + 160);
    GetMoveSpeed(&blood->velocity[2], speed + (unsigned short)BloodBurstPhase * 32 - rand() % half, 0, yaw - 320);
    GetMoveSpeed(&blood->velocity[3], speed + (unsigned short)BloodBurstPhase * 32 - rand() % half, 0, yaw + 320);
    blood->lifetime = 180;
    blood->gravity = gravity;
    for (j = 0; j < 4; j++)
        blood->age[j] = blood->lifetime;
    i = rand() & 3;
    for (j = 0; j <= i; j++)
    {
        blood->velocity[j].vy = -half - (unsigned short)BloodBurstPhase * 32 - rand() % half;
        blood->position[j] = *position;
        blood->age[j] = -j - (unsigned short)BloodBurstPhase * 4;
        blood->radial.radius[j] = rand() % 200 + 150;
    }
}
