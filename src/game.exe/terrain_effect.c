#include "actor_control.h"
#include "camera.h"
#include "item.h"
#include "map_model.h"
#include "map_object.h"
#include "terrain.h"

short GetTerrainEffect(TerrainProbe *probe)
{
    Actor *actor;
    /* The fourth word retains stack data, including SpawnArrow's aiming mode. */
    VECTOR direction;
    int lower, upper;
    short kind, index, target;

    if (TerrainEffectsDisabled)
        return MAP_ACTION_NONE;
    if ((probe->material & TERRAIN_CLASS_MASK) != TERRAIN_EFFECT)
        return MAP_ACTION_NONE;
    index = probe->material & 255;
    if (index >= MapObjectActionCount)
        return MAP_ACTION_NONE;
    kind = MapObjectActions[index].kind;
    if (kind == MAP_ACTION_NONE)
        return MAP_ACTION_NONE;
    if (kind == MAP_ACTION_FATAL_FALL) {
        if (CurrentActor == CameraActor && CurrentActor->health < 1) {
            CameraMode = CAMERA_WAIT_RECOVERY;
            MapAlternateLayout = 1;
        }
        return kind;
    }
    if (CurrentActor->health < 1)
        return MAP_ACTION_NONE;
    if (CurrentActor != CameraActor && !(CurrentActor->flags & ACTOR_VISIBLE))
        return MAP_ACTION_NONE;
    if (!((short)probe->material & TERRAIN_SHAPE_MASK)) {
        if (CurrentActor->position->vy != probe->floor)
            return MAP_ACTION_NONE;
    } else {
        lower = probe->floor;
        upper = lower + probe->height;
        if (upper < lower) {
            upper = lower;
            lower += probe->height;
        }
        if (CurrentActor->position->vy > upper || CurrentActor->position->vy < lower)
            return MAP_ACTION_NONE;
    }
    switch (kind) {
    case MAP_ACTION_BREAKING_FLOOR:
    case MAP_ACTION_SINKING_FLOOR:
        if (!(MapObjectActions[index].state & MAP_ACTION_TRIGGERED)) {
            MapObjectActions[index].state |= MAP_ACTION_TRIGGERED;
            MapDynamicObjects[MapObjectActions[index].target].breakage.attacker = CurrentActor;
        } else if (CurrentActor == CameraActor) {
            MapDynamicObjects[MapObjectActions[index].target].breakage.attacker = CurrentActor;
        }
        break;
    case MAP_ACTION_ARROW_TRAP:
    case MAP_ACTION_ARROW_TRAP_ALT:
        if (!(MapObjectActions[index].state & MAP_ACTION_TRIGGERED)) {
            actor = CurrentActor;
            MapObjectActions[index].state = MAP_ACTION_TRIGGERED;
            direction.vx = actor->position->vx - MapObjectActions[index].position.vx;
            direction.vy = actor->position->vy - (short)actor->height / 2 -
                MapObjectActions[index].position.vy;
            direction.vz = actor->position->vz - MapObjectActions[index].position.vz;
            PlayActorSound(&MapObjectActions[index].position, 61);
            SpawnArrow(&MapObjectActions[index].position, &direction);
        } else {
            kind = MAP_ACTION_NONE;
        }
        break;
    case MAP_ACTION_SPEAR_TRAP:
    case MAP_ACTION_SPEAR_TRAP_ALT:
        if (!(MapObjectActions[index].state & MAP_ACTION_TRIGGERED)) {
            MapObjectActions[index].state = MAP_ACTION_TRIGGERED;
            direction.vy = 0;
            direction.vx = ((-rsin(MapObjectActions[index].position.pad << 4) >> 7) * 1000) >> 5;
            direction.vz = ((-rcos(MapObjectActions[index].position.pad << 4) >> 7) * 1000) >> 5;
            PlayActorSound(&MapObjectActions[index].position, 63);
            SpawnSpearTrap(&MapObjectActions[index].position, &direction);
        } else {
            kind = MAP_ACTION_NONE;
        }
        break;
    case MAP_ACTION_SMOKE_TRAP:
    case MAP_ACTION_SMOKE_TRAP_ALT:
        if (!(MapObjectActions[index].state & MAP_ACTION_TRIGGERED)) {
            MapObjectActions[index].state = MAP_ACTION_TRIGGERED;
            direction.vy = 0;
            direction.vx = ((rsin(MapObjectActions[index].position.pad << 4) >> 7) * 5) >> 4;
            direction.vz = ((rcos(MapObjectActions[index].position.pad << 4) >> 7) * 5) >> 4;
            SpawnSmokeTrap(&MapObjectActions[index].position, &direction);
        } else {
            kind = MAP_ACTION_NONE;
        }
        break;
    case 0:
    case 1:
    case 2:
    case 3:
        if ((MapObjectActions[index].state & MAP_ACTION_TRIGGERED) ||
            MapDynamicObjects[MapObjectActions[index].target].model == -1) {
            kind = MAP_ACTION_NONE;
        } else {
            MapObjectActions[index].state = MAP_ACTION_TRIGGERED;
        }
        break;
    case MAP_ACTION_ROLLING_OBJECT:
        if (!(MapObjectActions[index].state & MAP_ACTION_TRIGGERED) &&
            MapDynamicObjects[MapObjectActions[index].target].model != -1) {
            GetTerrainHeight(MapObjectActions[index].position.vx,
                MapObjectActions[index].position.vy, MapObjectActions[index].position.vz, 2);
            if (TerrainCurrentNode)
                TerrainCurrentNode->material = (unsigned char)MapObjectActionCount | TERRAIN_EFFECT;
            target = MapObjectActions[index].target;
            MapObjectActions[index].state = MAP_ACTION_TRIGGERED;
            MapObjectActions[index].position.vx = -(rsin(MapDynamicObjects[target].yaw) >> 12) * 200;
            MapObjectActions[index].position.vz = -(rcos(MapDynamicObjects[target].yaw) >> 12) * 200;
            break;
        }
        kind = MAP_ACTION_NONE;
        break;
    case 4:
    case MAP_ACTION_ALARM:
    case 8:
    case 16:
    case 17:
    case 18:
    case MAP_ACTION_FATAL_FALL:
    case 20:
    case 21:
        break;
    }
    return kind;
}
