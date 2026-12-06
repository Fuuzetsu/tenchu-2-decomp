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
                case MAP_OBJECT_ALARM:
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
                case MAP_OBJECT_BREAKING_FLOOR:
                case MAP_OBJECT_SINKING_FLOOR:
                    if (ActorCollisions[contact].offset.flags & COLLISION_BLAST) {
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
                            MapDynamicObjects[i].model = MAP_OBJECT_NO_MODEL;
                            MapDynamicObjects[i].kind = MAP_OBJECT_NONINTERACTIVE;
                        }
                    }
                    break;
                case MAP_OBJECT_CUTTABLE:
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
                case MAP_OBJECT_BREAKABLE_BLOCKER:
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
                            MapDynamicObjects[i].model = MAP_OBJECT_NO_MODEL;
                            MapDynamicObjects[i].kind = MAP_OBJECT_NONINTERACTIVE;
                            GetTerrainHeight(MapDynamicObjects[i].position.vx,
                                             MapDynamicObjects[i].position.vy - 10,
                                             MapDynamicObjects[i].position.vz, 2);
                        } else if (ActorCollisions[contact].offset.flags & COLLISION_BLAST) {
                            SetModelPartCollision(&MapDynamicObjects[i].part, 0);
                            MapObjectFragmentBounds[0] = *(VECTOR *)MapDynamicObjects[i].part.coord.coord.t;
                            MapObjectFragmentBounds[1].vx = MapObjectFragmentBounds[1].vy =
                                MapObjectFragmentBounds[1].vz = 0;
                            PlayActorSound(&MapDynamicObjects[i].position, 0x38);
                            CreateFragmentEffect(MapObjectModels[MapDynamicObjects[i].model],
                                                 MapObjectFragmentBounds, &velocity, 180, 10);
                            MapDynamicObjects[i].model = MAP_OBJECT_NO_MODEL;
                            MapDynamicObjects[i].kind = MAP_OBJECT_NONINTERACTIVE;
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
                case MAP_OBJECT_ITEM_CONTAINER:
                case MAP_OBJECT_RANDOM_ITEM_CONTAINER:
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
                        MapDynamicObjects[i].model = MAP_OBJECT_NO_MODEL;
                        if (MapDynamicObjects[i].kind == MAP_OBJECT_ITEM_CONTAINER || rand() % 3 == 0)
                            DropHeldActorItem(0, (VECTOR *)MapDynamicObjects[i].part.coord.coord.t, 1);
                    } else if (ActorCollisions[contact].offset.flags & COLLISION_BLAST) {
                        SetModelPartCollision(&MapDynamicObjects[i].part, 0);
                        MapObjectFragmentBounds[0] = *(VECTOR *)MapDynamicObjects[i].part.coord.coord.t;
                        MapObjectFragmentBounds[1].vx = MapObjectFragmentBounds[1].vy =
                            MapObjectFragmentBounds[1].vz = 0;
                        CreateFragmentEffect(MapObjectModels[MapDynamicObjects[i].model],
                                             MapObjectFragmentBounds, &velocity, 180, 10);
                        MapDynamicObjects[i].model = MAP_OBJECT_NO_MODEL;
                        if (MapDynamicObjects[i].kind == MAP_OBJECT_ITEM_CONTAINER || rand() % 3 == 0)
                            DropHeldActorItem(0, (VECTOR *)MapDynamicObjects[i].part.coord.coord.t, 1);
                    } else
                        break;
                    MapDynamicObjects[i].kind = MAP_OBJECT_NONINTERACTIVE;
                    break;
                /* Other breakable layout IDs share the blade response. */
                case 12:
                case MAP_OBJECT_BREAKABLE_CONTAINER:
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
                        MapDynamicObjects[i].model = MAP_OBJECT_NO_MODEL;
                        MapDynamicObjects[i].kind = MAP_OBJECT_NONINTERACTIVE;
                        break;
                    }
                    /* fall through */
                case MAP_OBJECT_BLAST_BREAKABLE:
                    if (ActorCollisions[contact].offset.flags & COLLISION_BLAST) {
                        SetModelPartCollision(&MapDynamicObjects[i].part, 0);
                        MapObjectFragmentBounds[0] = *(VECTOR *)MapDynamicObjects[i].part.coord.coord.t;
                        MapObjectFragmentBounds[1].vx = MapObjectFragmentBounds[1].vy =
                            MapObjectFragmentBounds[1].vz = 0;
                        CreateFragmentEffect(MapObjectModels[MapDynamicObjects[i].model],
                                             MapObjectFragmentBounds, &velocity, 180, 10);
                        MapDynamicObjects[i].model = MAP_OBJECT_NO_MODEL;
                        MapDynamicObjects[i].kind = MAP_OBJECT_NONINTERACTIVE;
                    }
                    break;
                case MAP_OBJECT_EXPLOSIVE:
                    if ((ActorCollisions[contact].offset.flags & COLLISION_BODY) ||
                        ((ActorCollisions[contact].offset.flags & COLLISION_WEAPON) &&
                         (ActorCollisions[contact].offset.flags & 0x3f) != 10 &&
                         /* Retail indexes this exclusion by the object, not its contact. */
                         (ActorCollisions[i].offset.flags & 0x3f) != 18)) {
                        SpawnExplosion((VECTOR *)MapDynamicObjects[i].part.coord.coord.t, EXPLOSION_LARGE);
                        MapDynamicObjects[i].model = MAP_OBJECT_NO_MODEL;
                        MapDynamicObjects[i].kind = MAP_OBJECT_NONINTERACTIVE;
                        ActorCollisions[MapDynamicObjects[i].part.rotation.pad].offset.flags = 0x5007;
                        SetActorAlertPosition(ACTOR_ALERT_FULL_DURATION,
                            &MapDynamicObjects[i].position);
                    }
                    break;
                case MAP_OBJECT_SLIDING_DOOR:
                    if (ActorCollisions[contact].offset.flags & COLLISION_BODY) {
                        SetModelPartCollision(&MapDynamicObjects[i].part, 0);
                        MapDynamicObjects[i].kind = MAP_OBJECT_NONINTERACTIVE;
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
                case MAP_OBJECT_SWING_DOOR:
                case MAP_OBJECT_SWING_DOOR_ALT:
                    if (ActorCollisions[contact].offset.flags & COLLISION_BODY) {
                        targets = MapObjectActions[MapDynamicObjects[i].action].target;
                        value = targets;
                        second = (targets >> 8) & 255;
                        value &= 255;
                        if ((unsigned short)MapDynamicObjects[value].kind - (unsigned int)MAP_OBJECT_SWING_DOOR < 2) {
                            SetModelPartCollision(&MapDynamicObjects[value].part, 0);
                            MapDynamicObjects[value].kind = MAP_OBJECT_NONINTERACTIVE;
                            direction = MapDynamicObjects[value].yaw == 0 ?
                                CurrentCollisionDistance.vz : CurrentCollisionDistance.vx;
                            step = -32;
                            if (direction > 0)
                                step = 32;
                            MapDynamicObjects[value].state = step;
                        }
                        if ((unsigned short)MapDynamicObjects[second].kind - (unsigned int)MAP_OBJECT_SWING_DOOR < 2) {
                            SetModelPartCollision(&MapDynamicObjects[second].part, 0);
                            MapDynamicObjects[second].kind = MAP_OBJECT_NONINTERACTIVE;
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
