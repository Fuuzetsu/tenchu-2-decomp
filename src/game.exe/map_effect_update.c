#include "actor.h"
#include "screen_effect.h"
#include "camera.h"

int rand(void);

void UpdateMapEffects(short map)
{
    VECTOR wind, position;

    switch (map) {
    case GAME_MAP_GOHDA_CASTLE:
        if (!PlayerActor)
            return;
        if (!(rand() & 63))
            SpawnAmbientImpact();
        break;
    case GAME_MAP_KUBON_ISLAND:
        DrawPatternedScreenBlend(96, SCREEN_BLEND_UNIFORM, 1, 4);
        break;
    case GAME_MAP_DEMON_MOUNTAIN:
        DrawPatternedScreenBlend(64, SCREEN_BLEND_UNIFORM, 1, 4);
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
    case GAME_MAP_KEI_RESCUE:
    case GAME_MAP_SHADOW_PURSUIT:
    case 7:
    case GAME_MAP_TODA_WAR_CAMP:
    case GAME_MAP_ISLAND_FORT:
    case GAME_MAP_LABOR_SHORTAGE:
    case GAME_MAP_SECRET_HARBOR:
    case GAME_MAP_QUARANTINE_VILLAGE:
    case GAME_MAP_TEMPLE_OF_DREAMS:
        /* These entries use only the common ambient-water step below. */
        break;
    case GAME_MAP_CHERRY_TREE_HILL:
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
