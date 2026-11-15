#include "actor.h"
#include "camera.h"

int rand(void);

void UpdateMapEffects(short map)
{
    VECTOR wind, position;

    switch (map) {
    case 4:
        if (!PlayerActor)
            return;
        if (!(rand() & 63))
            SpawnAmbientImpact();
        break;
    case 10:
        DrawPatternedScreenBlend(96, 0, 1, 4);
        break;
    case 9:
        DrawPatternedScreenBlend(64, 0, 1, 4);
        if (!PlayerActor)
            return;
        if (!(rand() & 255)) {
            position = *PlayerActor->position;
            wind.vx = 512;
            wind.vy = 2048;
            wind.vz = 0;
            position.vx += CameraReferenceView.vrx - CameraReferenceView.vpx;
            position.vy -= 4096;
            position.vz += CameraReferenceView.vrz - CameraReferenceView.vpz;
            SpawnWindDebris(&position, &wind, 1);
        }
        break;
    case 5:
    case 6:
    case 7:
    case 8:
    case 11:
    case 12:
    case 13:
    case 14:
    case 15:
        /* These entries use only the common ambient-water step below. */
        break;
    case 16:
        if (!PlayerActor)
            return;
        if (!(rand() & 255)) {
            position = *PlayerActor->position;
            wind.vx = 512;
            wind.vy = 2048;
            wind.vz = 0;
            position.vx += CameraReferenceView.vrx - CameraReferenceView.vpx;
            position.vy -= 4096;
            position.vz += CameraReferenceView.vrz - CameraReferenceView.vpz;
            SpawnLeaves(&position, &wind, 1, 0);
        }
        break;
    }
    if (PlayerActor && !(rand() & 15))
        SpawnAmbientWaterRipple();
}
