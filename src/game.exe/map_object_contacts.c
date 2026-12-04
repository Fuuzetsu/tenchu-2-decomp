#include "actor_ai.h"
#include "actor_damage.h"
#include "map_model.h"
#include "map_object.h"
#include "model_fragment.h"

void *memset(void *destination, int value, unsigned int size);
int rand(void);

void UpdateMapObjectContacts(void)
{
    VECTOR velocity, secondary_velocity;
    int i, contact, value, depth, second;
    int direction, step;
    short targets;
    FragmentEffect *fragments;

    memset(&velocity, 0, sizeof(velocity));
    velocity.vy = -512;
    memset(&secondary_velocity, 0, sizeof(secondary_velocity));
    secondary_velocity.vy = -128;
    for (i = 0; i < MapDynamicObjectCount; i++) {
        if (MapDynamicObjects[i].model >= 0 &&
            !(MapCellSlots[MapDynamicObjects[i].cell] & MAP_CELL_STATUS_MASK) &&
            ActorCollisions[MapDynamicObjects[i].part.rotation.pad].position.pad) {
            NextModelCollision(0, 0);
            while ((contact = (short)NextModelCollision(&MapDynamicObjects[i].part, -1)) >= 0) {
                switch (MapDynamicObjects[i].kind) {
                case 5:
                    if (ActorCollisions[contact].owner == PlayerActor &&
                        (ActorCollisions[contact].offset.flags & 0x0a) != 0x0a &&
                        (ActorCollisions[contact].offset.flags & 0x0e) != 0x0e &&
                        (ActorCollisions[contact].offset.flags & 0x12) != 0x12 &&
                        (ActorCollisions[contact].offset.flags & 0x19) != 0x19 &&
                        (ActorCollisions[contact].offset.flags & 0x1c) != 0x1c &&
                        !(MapObjectActions[MapDynamicObjects[i].action].state & MAP_ACTION_TRIGGERED)) {
                        MapObjectActions[MapDynamicObjects[i].action].state = MAP_ACTION_TRIGGERED;
                        RumbleActor(ActorCollisions[contact].owner, 1, 3);
                        PlayActorSound(PlayerActor->position, 0x3e);
                        SetActorAlertPosition(ACTOR_ALERT_FULL_DURATION, PlayerActor->position);
                    }
                    break;
                case 6:
                case 7:
                    if (ActorCollisions[contact].offset.flags & 0x100) {
                        SetModelPartCollision(&MapDynamicObjects[i].part, 0);
                        MapObjectFragmentBounds[0] = *(VECTOR *)MapDynamicObjects[i].part.coord.coord.t;
                        MapObjectFragmentBounds[1].vx = MapObjectFragmentBounds[1].vy =
                            MapObjectFragmentBounds[1].vz = 0;
                        CreateFragmentEffect(MapObjectModels[MapDynamicObjects[i].model],
                                             MapObjectFragmentBounds, &velocity, 180, 10);
                        value = (short)FindMapObjectAction(MapDynamicObjects[i].kind, i);
                        if (value >= 0)
                            MapObjectActions[value].state = MAP_ACTION_TRIGGERED | 50;
                        else {
                            MapDynamicObjects[i].model = -1;
                            MapDynamicObjects[i].kind = -1;
                        }
                    }
                    break;
                case 14:
                    if (MapDynamicObjects[i].action == 0 &&
                        (ActorCollisions[contact].offset.flags & COLLISION_WEAPON) &&
                        !(ActorCollisions[contact].offset.flags & 0x3f)) {
                        RumbleActor(ActorCollisions[contact].owner, 2, 1);
                        PlayActorSound(&MapDynamicObjects[i].position, 0x38);
                        SetModelPartCollision(&MapDynamicObjects[i].part, 0);
                        MapDynamicObjects[i].breakage.attacker = ActorCollisions[contact].owner;
                        MapDynamicObjects[i].action = 1;
                    }
                    break;
                case 20:
                    if (MapDynamicObjects[i].action == 0) {
                        if ((ActorCollisions[contact].offset.flags & COLLISION_WEAPON) &&
                            !(ActorCollisions[contact].offset.flags & 0x3f)) {
                            RumbleActor(ActorCollisions[contact].owner, 2, 1);
                            SetModelPartCollision(&MapDynamicObjects[i].part, 0);
                            MapObjectFragmentBounds[0] = *(VECTOR *)MapDynamicObjects[i].part.coord.coord.t;
                            MapObjectFragmentBounds[0].vx -=
                                MapObjectDimensions[MapDynamicObjects[i].model].half_width;
                            MapObjectFragmentBounds[0].vz -=
                                MapObjectDimensions[MapDynamicObjects[i].model].half_depth;
                            MapObjectFragmentBounds[0].vy -=
                                MapObjectDimensions[MapDynamicObjects[i].model].top;
                            MapObjectFragmentBounds[1].vx =
                                MapObjectDimensions[MapDynamicObjects[i].model].half_width << 1;
                            MapObjectFragmentBounds[1].vz =
                                MapObjectDimensions[MapDynamicObjects[i].model].half_depth << 1;
                            MapObjectFragmentBounds[1].vy =
                                MapObjectDimensions[MapDynamicObjects[i].model].top << 1;
                            PlayActorSound(&MapDynamicObjects[i].position, 0x38);
                            fragments = CreateFragmentEffect(MapObjectModels[MapDynamicObjects[i].model],
                                                             MapObjectFragmentBounds, &velocity, 10, 7);
                            fragments->age = 45;
                            MapDynamicObjects[i].model = -1;
                            MapDynamicObjects[i].kind = -1;
                            GetTerrainHeight(MapDynamicObjects[i].position.vx,
                                             MapDynamicObjects[i].position.vy - 10,
                                             MapDynamicObjects[i].position.vz, 2);
                        } else if (ActorCollisions[contact].offset.flags & 0x100) {
                            SetModelPartCollision(&MapDynamicObjects[i].part, 0);
                            MapObjectFragmentBounds[0] = *(VECTOR *)MapDynamicObjects[i].part.coord.coord.t;
                            MapObjectFragmentBounds[1].vx = MapObjectFragmentBounds[1].vy =
                                MapObjectFragmentBounds[1].vz = 0;
                            PlayActorSound(&MapDynamicObjects[i].position, 0x38);
                            CreateFragmentEffect(MapObjectModels[MapDynamicObjects[i].model],
                                                 MapObjectFragmentBounds, &velocity, 180, 10);
                            MapDynamicObjects[i].model = -1;
                            MapDynamicObjects[i].kind = -1;
                            GetTerrainHeight(MapDynamicObjects[i].position.vx,
                                             MapDynamicObjects[i].position.vy - 10,
                                             MapDynamicObjects[i].position.vz, 2);
                        } else
                            break;
                        if (TerrainLastNode &&
                            (TerrainLastNode->material & TERRAIN_CLASS_MASK) == TERRAIN_BLOCKER)
                            TerrainLastNode->material &= 0xf0ff;
                    }
                    break;
                case 11:
                case 15:
                    if ((ActorCollisions[contact].offset.flags & COLLISION_WEAPON) &&
                        !(ActorCollisions[contact].offset.flags & 0x3f)) {
                        RumbleActor(ActorCollisions[contact].owner, 2, 1);
                        SetModelPartCollision(&MapDynamicObjects[i].part, 0);
                        MapObjectFragmentBounds[0] = *(VECTOR *)MapDynamicObjects[i].part.coord.coord.t;
                        MapObjectFragmentBounds[0].vx -=
                            MapObjectDimensions[MapDynamicObjects[i].model].half_width;
                        MapObjectFragmentBounds[0].vz -=
                            MapObjectDimensions[MapDynamicObjects[i].model].half_depth;
                        MapObjectFragmentBounds[0].vy -= MapObjectDimensions[MapDynamicObjects[i].model].top;
                        MapObjectFragmentBounds[1].vx =
                            MapObjectDimensions[MapDynamicObjects[i].model].half_width << 1;
                        MapObjectFragmentBounds[1].vz =
                            MapObjectDimensions[MapDynamicObjects[i].model].half_depth << 1;
                        MapObjectFragmentBounds[1].vy =
                            MapObjectDimensions[MapDynamicObjects[i].model].top << 1;
                        PlayActorSound(&MapDynamicObjects[i].position, 0x38);
                        fragments = CreateFragmentEffect(MapObjectModels[MapDynamicObjects[i].model],
                                                         MapObjectFragmentBounds, &velocity, 10, 7);
                        fragments->age = 45;
                        MapDynamicObjects[i].model = -1;
                        if (MapDynamicObjects[i].kind == 11 || rand() % 3 == 0)
                            DropHeldActorItem(0, (VECTOR *)MapDynamicObjects[i].part.coord.coord.t, 1);
                    } else if (ActorCollisions[contact].offset.flags & 0x100) {
                        SetModelPartCollision(&MapDynamicObjects[i].part, 0);
                        MapObjectFragmentBounds[0] = *(VECTOR *)MapDynamicObjects[i].part.coord.coord.t;
                        MapObjectFragmentBounds[1].vx = MapObjectFragmentBounds[1].vy =
                            MapObjectFragmentBounds[1].vz = 0;
                        CreateFragmentEffect(MapObjectModels[MapDynamicObjects[i].model],
                                             MapObjectFragmentBounds, &velocity, 180, 10);
                        MapDynamicObjects[i].model = -1;
                        if (MapDynamicObjects[i].kind == 11 || rand() % 3 == 0)
                            DropHeldActorItem(0, (VECTOR *)MapDynamicObjects[i].part.coord.coord.t, 1);
                    } else
                        break;
                    MapDynamicObjects[i].kind = -1;
                    break;
                case 12:
                case 13:
                case 16:
                    if ((ActorCollisions[contact].offset.flags & COLLISION_WEAPON) &&
                        !(ActorCollisions[contact].offset.flags & 0x3f)) {
                        RumbleActor(ActorCollisions[contact].owner, 2, 1);
                        SetModelPartCollision(&MapDynamicObjects[i].part, 0);
                        MapObjectFragmentBounds[0] = *(VECTOR *)MapDynamicObjects[i].part.coord.coord.t;
                        MapObjectFragmentBounds[0].vx -=
                            MapObjectDimensions[MapDynamicObjects[i].model].half_width;
                        MapObjectFragmentBounds[0].vz -=
                            MapObjectDimensions[MapDynamicObjects[i].model].half_depth;
                        MapObjectFragmentBounds[0].vy -= MapObjectDimensions[MapDynamicObjects[i].model].top;
                        MapObjectFragmentBounds[1].vx =
                            MapObjectDimensions[MapDynamicObjects[i].model].half_width << 1;
                        MapObjectFragmentBounds[1].vz =
                            MapObjectDimensions[MapDynamicObjects[i].model].half_depth << 1;
                        MapObjectFragmentBounds[1].vy =
                            MapObjectDimensions[MapDynamicObjects[i].model].top << 1;
                        PlayActorSound(&MapDynamicObjects[i].position, 0x38);
                        fragments = CreateFragmentEffect(MapObjectModels[MapDynamicObjects[i].model],
                                                         MapObjectFragmentBounds, &velocity, 10, 7);
                        fragments->age = 45;
                        MapDynamicObjects[i].model = -1;
                        MapDynamicObjects[i].kind = -1;
                        break;
                    }
                    /* fall through */
                case 10:
                    if (ActorCollisions[contact].offset.flags & 0x100) {
                        SetModelPartCollision(&MapDynamicObjects[i].part, 0);
                        MapObjectFragmentBounds[0] = *(VECTOR *)MapDynamicObjects[i].part.coord.coord.t;
                        MapObjectFragmentBounds[1].vx = MapObjectFragmentBounds[1].vy =
                            MapObjectFragmentBounds[1].vz = 0;
                        CreateFragmentEffect(MapObjectModels[MapDynamicObjects[i].model],
                                             MapObjectFragmentBounds, &velocity, 180, 10);
                        MapDynamicObjects[i].model = -1;
                        MapDynamicObjects[i].kind = -1;
                    }
                    break;
                case 4:
                    if ((ActorCollisions[contact].offset.flags & COLLISION_BODY) ||
                        ((ActorCollisions[contact].offset.flags & COLLISION_WEAPON) &&
                         (ActorCollisions[contact].offset.flags & 0x3f) != 10 &&
                         /* Retail indexes this exclusion by the object, not its contact. */
                         (ActorCollisions[i].offset.flags & 0x3f) != 18)) {
                        SpawnExplosion((VECTOR *)MapDynamicObjects[i].part.coord.coord.t, 0);
                        MapDynamicObjects[i].model = -1;
                        MapDynamicObjects[i].kind = -1;
                        ActorCollisions[MapDynamicObjects[i].part.rotation.pad].offset.flags = 0x5007;
                        SetActorAlertPosition(ACTOR_ALERT_FULL_DURATION,
                            &MapDynamicObjects[i].position);
                    }
                    break;
                case 0:
                    if (ActorCollisions[contact].offset.flags & COLLISION_BODY) {
                        SetModelPartCollision(&MapDynamicObjects[i].part, 0);
                        MapDynamicObjects[i].kind = -1;
                        if (!(MapObjectActions[MapDynamicObjects[i].action].state & MAP_ACTION_TRIGGERED))
                            MapObjectActions[MapDynamicObjects[i].action].state = MAP_ACTION_TRIGGERED;
                        value = MapObjectDimensions[MapDynamicObjects[i].model].half_width;
                        depth = MapObjectDimensions[MapDynamicObjects[i].model].half_depth;
                        if (value < depth)
                            value = depth;
                        value = (value << 1) / 25;
                        MapDynamicObjects[i].action = ((-rsin(MapDynamicObjects[i].yaw + 1024) >> 7) * value) >> 5;
                        MapDynamicObjects[i].state = ((-rcos(MapDynamicObjects[i].yaw + 1024) >> 7) * value) >> 5;
                    }
                    break;
                case 1:
                case 2:
                    if (ActorCollisions[contact].offset.flags & COLLISION_BODY) {
                        targets = MapObjectActions[MapDynamicObjects[i].action].target;
                        value = targets;
                        second = (targets >> 8) & 255;
                        value &= 255;
                        if ((unsigned short)MapDynamicObjects[value].kind - 1U < 2) {
                            SetModelPartCollision(&MapDynamicObjects[value].part, 0);
                            MapDynamicObjects[value].kind = -1;
                            direction = MapDynamicObjects[value].yaw == 0 ?
                                CurrentCollisionDistance.vz : CurrentCollisionDistance.vx;
                            step = -32;
                            if (direction > 0)
                                step = 32;
                            MapDynamicObjects[value].state = step;
                        }
                        if ((unsigned short)MapDynamicObjects[second].kind - 1U < 2) {
                            SetModelPartCollision(&MapDynamicObjects[second].part, 0);
                            MapDynamicObjects[second].kind = -1;
                            direction = MapDynamicObjects[second].yaw == 0 ?
                                CurrentCollisionDistance.vz : CurrentCollisionDistance.vx;
                            step = -32;
                            if (direction <= 0)
                                step = 32;
                            MapDynamicObjects[second].state = step;
                        }
                        if (!(MapObjectActions[MapDynamicObjects[i].action].state & MAP_ACTION_TRIGGERED))
                            MapObjectActions[MapDynamicObjects[i].action].state = MAP_ACTION_TRIGGERED;
                    }
                    break;
                }
            }
        }
    }
}
