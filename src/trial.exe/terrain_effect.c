#include "actor_control.h"
#include "camera.h"
#include "item.h"
#include "map_model.h"
#include "map_object.h"
#include "terrain.h"

short GetTerrainEffect(TerrainProbe *probe)
{
    /* Only arrows initialize pad; the other traps retain that stack word. */
    VECTOR direction;
    int lower, upper;
    short kind, index;

    if (TerrainEffectsDisabled)
        return -1;
    if ((probe->material & TERRAIN_CLASS_MASK) != TERRAIN_EFFECT)
        return -1;
    index = probe->material & 255;
    if (index >= MapObjectActionCount)
        return -1;
    kind = MapObjectActions[index].kind;
    if (kind == -1)
        return -1;
    if (kind == 19) {
        if (CurrentActor == CameraActor && CurrentActor->health < 1 &&
            (CurrentActor->kind < 16 || CurrentActor->kind > 17)) {
            CameraMode = CAMERA_WAIT_RECOVERY;
        }
        return kind;
    }
    if (CurrentActor->health < 1)
        return -1;
    if (CurrentActor != CameraActor && !(CurrentActor->flags & ACTOR_VISIBLE))
        return -1;
    if (!((short)probe->material & TERRAIN_SHAPE_MASK)) {
        if (CurrentActor->position->vy != probe->floor)
            return -1;
    } else {
        lower = probe->floor;
        upper = lower + probe->height;
        if (upper < lower) {
            upper = lower;
            lower += probe->height;
        }
        if (CurrentActor->position->vy > upper || CurrentActor->position->vy < lower)
            return -1;
    }
    switch (kind) {
    case 6:
    case 7:
        if (!(MapObjectActions[index].state & 0x8000)) {
            MapObjectActions[index].state |= 0x8000;
            MapDynamicObjects[MapObjectActions[index].target].breakage.attacker = CurrentActor;
        } else if (CurrentActor == CameraActor) {
            MapDynamicObjects[MapObjectActions[index].target].breakage.attacker = CurrentActor;
        }
        break;
    case 12:
    case 13:
        if (!(MapObjectActions[index].state & 0x8000)) {
            MapObjectActions[index].state = 0x8000;
            /* Trial arrows fire along the trap's stored orientation. */
            direction.vy = 0;
            direction.vx = ((rsin(MapObjectActions[index].position.pad << 4) >> 7) * 1000) >> 5;
            direction.vz = ((rcos(MapObjectActions[index].position.pad << 4) >> 7) * 1000) >> 5;
            direction.pad = 1;
            PlayActorSound(&MapObjectActions[index].position, 61);
            SpawnArrow(&MapObjectActions[index].position, &direction);
        } else {
            kind = -1;
        }
        break;
    case 10:
    case 11:
        if (!(MapObjectActions[index].state & 0x8000)) {
            MapObjectActions[index].state = 0x8000;
            direction.vy = 0;
            direction.vx = ((-rsin(MapObjectActions[index].position.pad << 4) >> 7) * 1000) >> 5;
            direction.vz = ((-rcos(MapObjectActions[index].position.pad << 4) >> 7) * 1000) >> 5;
            PlayActorSound(&MapObjectActions[index].position, 63);
            SpawnSpearTrap(&MapObjectActions[index].position, &direction);
        } else {
            kind = -1;
        }
        break;
    case 14:
    case 15:
        if (!(MapObjectActions[index].state & 0x8000)) {
            MapObjectActions[index].state = 0x8000;
            direction.vy = 0;
            direction.vx = ((rsin(MapObjectActions[index].position.pad << 4) >> 7) * 5) >> 4;
            direction.vz = ((rcos(MapObjectActions[index].position.pad << 4) >> 7) * 5) >> 4;
            SpawnSmokeTrap(&MapObjectActions[index].position, &direction);
        } else {
            kind = -1;
        }
        break;
    case 4:
    case 5:
    case 8:
    case 9:
    case 16:
    case 17:
    case 18:
    case 19:
        break;
    }
    return kind;
}
