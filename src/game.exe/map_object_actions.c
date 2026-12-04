#include "actor_ai.h"
#include "actor_damage.h"
#include "map_object.h"
#include "model_fragment.h"
#include "terrain.h"

void *memset(void *destination, int value, unsigned int size);

void UpdateMapObjectActions(void)
{
    VECTOR velocity, secondary_velocity;
    int i, target, first, height, x, z, difference;
    unsigned short targets;
    MapDynamicObject *object;
    VECTOR *contact_position;

    memset(&velocity, 0, sizeof(velocity));
    velocity.vy = -512;
    memset(&secondary_velocity, 0, sizeof(secondary_velocity));
    secondary_velocity.vy = -128;
    for (i = 0; i < MapObjectActionCount; i++) {
        if (!(MapObjectActions[i].state & MAP_ACTION_TRIGGERED))
            continue;
        switch (MapObjectActions[i].kind) {
        case MAP_ACTION_ALARM:
            MapObjectActions[i].state++;
            if ((MapObjectActions[i].state & MAP_ACTION_TICK_MASK) > 60)
                MapObjectActions[i].state = 0;
            break;
        case MAP_ACTION_BREAKING_FLOOR:
            MapObjectActions[i].state = (MapObjectActions[i].state + 1) & MAP_ACTION_TICK_MASK;
            target = MapObjectActions[i].target;
            RumbleActor(MapDynamicObjects[target].breakage.attacker, 2, 1);
            PlayActorSound(&MapDynamicObjects[target].position, 0x3c);
            if (MapObjectActions[i].state > 30) {
                if (MapObjectActions[i].state == 31) {
                    MapActionFragmentBounds[0] = *(VECTOR *)MapDynamicObjects[target].part.coord.coord.t;
                    MapActionFragmentBounds[1].vx = MapActionFragmentBounds[1].vz = 2000;
                    MapActionFragmentBounds[1].vy = 100;
                    MapActionFragmentBounds[0].vx -= 1000;
                    MapActionFragmentBounds[0].vz -= 1000;
                    MapActionFragmentBounds[0].vy += 1000;
                    CreateFragmentEffect(MapObjectModels[MapDynamicObjects[target].model],
                        MapActionFragmentBounds, &secondary_velocity, 10, 15);
                }
                PlayActorSound(&MapDynamicObjects[target].position, 0x38);
                GetTerrainHeight(MapDynamicObjects[target].position.vx,
                    MapDynamicObjects[target].position.vy - 500,
                    MapDynamicObjects[target].position.vz, 2);
                if (TerrainCurrentNode) {
                    TerrainCurrentNode->coverage_mask = TERRAIN_COVERAGE_EMPTY;
                    TerrainCurrentNode->material = (unsigned char)MapObjectActionCount |
                        TERRAIN_EFFECT | TERRAIN_MASKED_RECTANGLE;
                }
                MapObjectActions[i].state = 0;
                MapDynamicObjects[target].model = MAP_OBJECT_NO_MODEL;
                MapDynamicObjects[target].kind = MAP_OBJECT_NONINTERACTIVE;
            }
            break;
        case MAP_ACTION_SINKING_FLOOR:
            MapObjectActions[i].state = (MapObjectActions[i].state + 1) & MAP_ACTION_TICK_MASK;
            target = MapObjectActions[i].target;
            RumbleActor(MapDynamicObjects[target].breakage.attacker, 2, 1);
            GetTerrainHeight(MapDynamicObjects[target].position.vx,
                MapDynamicObjects[target].position.vy - 500,
                MapDynamicObjects[target].position.vz, 2);
            if (TerrainCurrentNode)
                TerrainCurrentNode->y += 2;
            MapDynamicObjects[target].position.vy += 20;
            PlayActorSound(&MapDynamicObjects[target].position, 0x3c);
            if (MapObjectActions[i].state > 40) {
                if (MapObjectActions[i].state == 41) {
                    MapActionFragmentBounds[0] = *(VECTOR *)MapDynamicObjects[target].part.coord.coord.t;
                    MapActionFragmentBounds[1].vx = MapActionFragmentBounds[1].vz = 2000;
                    MapActionFragmentBounds[1].vy = 100;
                    MapActionFragmentBounds[0].vx -= 1000;
                    MapActionFragmentBounds[0].vz -= 1000;
                    MapActionFragmentBounds[0].vy += 1000;
                    PlayActorSound(&MapDynamicObjects[target].position, 0x38);
                    CreateFragmentEffect(MapObjectModels[MapDynamicObjects[target].model],
                        MapActionFragmentBounds, &secondary_velocity, 10, 15);
                }
                if (TerrainCurrentNode) {
                    TerrainCurrentNode->y = 0;
                    TerrainCurrentNode->coverage_mask = TERRAIN_COVERAGE_EMPTY;
                    TerrainCurrentNode->material = (unsigned char)MapObjectActionCount |
                        TERRAIN_EFFECT | TERRAIN_MASKED_RECTANGLE;
                }
                MapObjectActions[i].state = 0;
                MapDynamicObjects[target].model = MAP_OBJECT_NO_MODEL;
                MapDynamicObjects[target].kind = MAP_OBJECT_NONINTERACTIVE;
            }
            break;
        case MAP_ACTION_SPEAR_TRAP:
        case MAP_ACTION_SPEAR_TRAP_ALT:
            MapObjectActions[i].state++;
            if ((MapObjectActions[i].state & MAP_ACTION_TICK_MASK) > 150)
                MapObjectActions[i].state = 0;
            break;
        case MAP_ACTION_ARROW_TRAP:
        case MAP_ACTION_ARROW_TRAP_ALT:
            MapObjectActions[i].state++;
            if ((MapObjectActions[i].state & MAP_ACTION_TICK_MASK) > 150)
                MapObjectActions[i].state = 0;
            break;
        case MAP_ACTION_SMOKE_TRAP:
        case MAP_ACTION_SMOKE_TRAP_ALT:
            MapObjectActions[i].state++;
            if ((MapObjectActions[i].state & MAP_ACTION_TICK_MASK) > 300)
                MapObjectActions[i].state = 0;
            break;
        case MAP_ACTION_SLIDING_DOOR:
            MapObjectActions[i].state++;
            if ((MapObjectActions[i].state & MAP_ACTION_TICK_MASK) > 25)
                MapObjectActions[i].state = 0;
            target = MapObjectActions[i].target;
            MapDynamicObjects[target].position.vx += MapDynamicObjects[target].action;
            MapDynamicObjects[target].position.vz += MapDynamicObjects[target].state;
            break;
        case MAP_ACTION_SWING_DOOR:
        case MAP_ACTION_SWING_DOOR_ALT:
            MapObjectActions[i].state++;
            if ((MapObjectActions[i].state & MAP_ACTION_TICK_MASK) > 32)
                MapObjectActions[i].state = 0;
            targets = MapObjectActions[i].target;
            first = targets & 255;
            target = targets >> 8;
            if (MapDynamicObjects[first].action == i)
                MapDynamicObjects[first].yaw = (MapDynamicObjects[first].yaw +
                    MapDynamicObjects[first].state) & 4095;
            if (MapDynamicObjects[target].action == i)
                MapDynamicObjects[target].yaw = (MapDynamicObjects[target].yaw +
                    MapDynamicObjects[target].state) & 4095;
            if ((MapObjectActions[i].state & MAP_ACTION_TICK_MASK) == 1)
                PlayActorSound(&MapDynamicObjects[first].position, 0x28);
            break;
        case MAP_ACTION_ROLLING_OBJECT:
            target = MapObjectActions[i].target;
            height = GetTerrainHeight(MapDynamicObjects[target].position.vx + MapObjectActions[i].position.vx,
                MapDynamicObjects[target].position.vy,
                MapDynamicObjects[target].position.vz + MapObjectActions[i].position.vz, 2);
            if (height == TERRAIN_MISSING || height - 250 < MapDynamicObjects[target].position.vy) {
                MapObjectActions[i].state = 0;
                first = MapDynamicObjects[target].part.rotation.pad;
                if (first != -1)
                    ActorCollisions[first].offset.flags = COLLISION_OBJECT;
                PlayActorSound(&MapDynamicObjects[target].position, 0x33);
                MapActionFragmentBounds[0] = *(VECTOR *)MapDynamicObjects[target].part.coord.coord.t;
                MapActionFragmentBounds[1].vx = MapActionFragmentBounds[1].vz = 0;
                MapActionFragmentBounds[1].vy = -1500;
                CreateFragmentEffect(MapObjectModels[MapDynamicObjects[target].model],
                    MapActionFragmentBounds, &velocity, 180, 10);
                MapObjectActions[i].state = 0;
                MapDynamicObjects[target].model = MAP_OBJECT_NO_MODEL;
                MapDynamicObjects[target].kind = MAP_OBJECT_NONINTERACTIVE;
                SetActorAlertPosition(ACTOR_ALERT_FULL_DURATION,
                    &MapDynamicObjects[target].position);
            } else {
                first = MapDynamicObjects[target].part.rotation.pad;
                if (first != -1)
                    ActorCollisions[first].offset.flags = 0x501d;
                x = MapObjectActions[i].position.vx;
                z = MapObjectActions[i].position.vz;
                difference = MapDynamicObjects[target].position.vy + 500;
                object = &MapDynamicObjects[target];
                difference = height - difference;
                if (difference < 0)
                    difference = -difference;
                if (difference > 150) {
                    height = object->position.vy + 750;
                    x >>= 1;
                    z >>= 1;
                }
                object->position.vy = height - 500;
                object->position.vx += x;
                object->position.vz += z;
                object->position.pad += 113;
                ((VECTOR *)object->part.coord.coord.t)->vx += x;
                contact_position = (VECTOR *)object->part.coord.coord.t;
                contact_position->vy = height;
                contact_position->vz += z;
                object->part.coord.flg = 0;
                if ((MapObjectActions[i].state & 15) == 0)
                    PlayActorSound(&object->position, 0x37);
                MapObjectActions[i].state++;
            }
            break;
        case 3:
        case 4:
        case 8:
        case 16:
        case 17:
        case 18:
        case MAP_ACTION_FATAL_FALL:
        case 20:
        case 21:
            break;
        }
    }
}
