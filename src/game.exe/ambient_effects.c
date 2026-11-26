#include "actor.h"
#include "camera.h"

int rand(void);

void SpawnAmbientWaterRipple(void)
{
    VECTOR position = *PlayerActor->position;
    int height;

    position.vy -= 4096;
    if (rand() & 3) {
        position.vx += CameraReferenceView.vrx - CameraReferenceView.vpx +
            (rand() & 4095) - 2048;
        position.vz += CameraReferenceView.vrz - CameraReferenceView.vpz +
            (rand() & 4095) - 2048;
    }
    height = GetTerrainHeight(position.vx, position.vy, position.vz,
                              TERRAIN_HEIGHT_BASE);
    if (height != TERRAIN_MISSING &&
        (TerrainCurrentNode->material & TERRAIN_CLASS_MASK) == TERRAIN_WATER) {
        position.vy = height;
        SpawnWaterRipple(&position, (rand() & 15) + 20);
    }
}

void SpawnAmbientImpact(void)
{
    VECTOR position = *PlayerActor->position;
    VECTOR direction;
    PointEffect *points;

    position.vx += (rand() & 4095) - 2048;
    position.vz += (rand() & 4095) - 2048;
    position.vy -= 4096;
    direction.vx = position.vx - PlayerActor->position->vx;
    direction.vy = 2048;
    direction.vz = position.vz - PlayerActor->position->vz;
    VectorNormal(&direction, &direction);
    direction.vx >>= 2;
    direction.vz >>= 2;
    points = SpawnDirectionalBlood(&position, &direction, 0x3070, 1);
    points->lifetime = 120;
}
