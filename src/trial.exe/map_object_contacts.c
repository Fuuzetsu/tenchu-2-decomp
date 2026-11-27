#include "actor_ai.h"
#include "actor_damage.h"
#include "map_object.h"
#include "model_fragment.h"

void *memset(void *destination, int value, unsigned int size);

void UpdateMapObjectContacts(void)
{
    VECTOR velocity, secondary_velocity;
    int i, contact, value;
    FragmentEffect *fragments;

    /* Both work vectors are initialized in retail, although trial only uses one. */
    memset(&velocity, 0, sizeof(velocity));
    velocity.vy = -512;
    memset(&secondary_velocity, 0, sizeof(secondary_velocity));
    secondary_velocity.vy = -128;
    for (i = 0; i < MapDynamicObjectCount; i++) {
        /* Trial has no map-cell visibility gate here. */
        if (MapDynamicObjects[i].model >= 0 &&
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
                        CreateFragmentEffect(TrialMapObjectModels[MapDynamicObjects[i].model],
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
                case 11:
                case 13:
                case 15:
                    if ((ActorCollisions[contact].offset.flags & COLLISION_WEAPON) &&
                        !(ActorCollisions[contact].offset.flags & 0x3f)) {
                        RumbleActor(ActorCollisions[contact].owner, 2, 1);
                        SetModelPartCollision(&MapDynamicObjects[i].part, 0);
                        MapObjectFragmentBounds[0] = *(VECTOR *)MapDynamicObjects[i].part.coord.coord.t;
                        MapObjectFragmentBounds[0].vx -= 500;
                        MapObjectFragmentBounds[0].vz -= 500;
                        MapObjectFragmentBounds[0].vy -= 500;
                        MapObjectFragmentBounds[1].vy = MapObjectFragmentBounds[1].vz =
                            MapObjectFragmentBounds[1].vx = 1000;
                        PlayActorSound(&MapDynamicObjects[i].position, 0x38);
                        fragments = CreateFragmentEffect(TrialMapObjectModels[MapDynamicObjects[i].model],
                                                         MapObjectFragmentBounds, &velocity, 10, 7);
                        fragments->age = 45;
                        MapDynamicObjects[i].model = -1;
                        MapDynamicObjects[i].kind = -1;
                    } else if (ActorCollisions[contact].offset.flags & 0x100) {
                        SetModelPartCollision(&MapDynamicObjects[i].part, 0);
                        MapObjectFragmentBounds[0] = *(VECTOR *)MapDynamicObjects[i].part.coord.coord.t;
                        MapObjectFragmentBounds[1].vx = MapObjectFragmentBounds[1].vy =
                            MapObjectFragmentBounds[1].vz = 0;
                        CreateFragmentEffect(TrialMapObjectModels[MapDynamicObjects[i].model],
                                             MapObjectFragmentBounds, &velocity, 180, 10);
                        MapDynamicObjects[i].model = -1;
                        MapDynamicObjects[i].kind = -1;
                    }
                    break;
                case 4:
                    if ((ActorCollisions[contact].offset.flags & COLLISION_BODY) ||
                        ((ActorCollisions[contact].offset.flags & COLLISION_WEAPON) &&
                         (ActorCollisions[contact].offset.flags & 0x3f) != 10 &&
                         /* This exclusion uses the object index, not the contact. */
                         (ActorCollisions[i].offset.flags & 0x3f) != 18)) {
                        SpawnExplosion((VECTOR *)MapDynamicObjects[i].part.coord.coord.t, 0);
                        MapDynamicObjects[i].model = -1;
                        MapDynamicObjects[i].kind = -1;
                        ActorCollisions[MapDynamicObjects[i].part.rotation.pad].offset.flags = 0x5007;
                        SetActorAlertPosition(ACTOR_ALERT_FULL_DURATION,
                            &MapDynamicObjects[i].position);
                    }
                    break;
                }
            }
        }
    }
}
