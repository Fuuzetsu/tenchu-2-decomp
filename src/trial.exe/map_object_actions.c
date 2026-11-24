#include "actor_damage.h"
#include "map_object.h"
#include "model_fragment.h"
#include "terrain.h"

void *memset(void *destination, int value, unsigned int size);

void UpdateMapObjectActions(void)
{
    VECTOR velocity, secondary_velocity;
    int i, target;

    /* Both initializations remain in trial; its retained cases use only the second vector. */
    memset(&velocity, 0, sizeof(velocity));
    velocity.vy = -512;
    memset(&secondary_velocity, 0, sizeof(secondary_velocity));
    secondary_velocity.vy = -128;
    for (i = 0; i < MapObjectActionCount; i++) {
        if (!(MapObjectActions[i].state & 0x8000))
            continue;
        switch (MapObjectActions[i].kind) {
        case 5:
            MapObjectActions[i].state++;
            if ((MapObjectActions[i].state & 0x7fff) > 60)
                MapObjectActions[i].state = 0;
            break;
        case 6:
            MapObjectActions[i].state = (MapObjectActions[i].state + 1) & 0x7fff;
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
                    CreateFragmentEffect(TrialMapObjectModels[MapDynamicObjects[target].model],
                        MapActionFragmentBounds, &secondary_velocity, 10, 15);
                }
                PlayActorSound(&MapDynamicObjects[target].position, 0x38);
                GetTerrainHeight(MapDynamicObjects[target].position.vx,
                    MapDynamicObjects[target].position.vy - 500,
                    MapDynamicObjects[target].position.vz, 2);
                if (TerrainCurrentNode) {
                    TerrainCurrentNode->division = 0;
                    TerrainCurrentNode->material = (unsigned char)MapObjectActionCount | 0x4400;
                }
                MapObjectActions[i].state = 0;
                MapDynamicObjects[target].model = -1;
                MapDynamicObjects[target].kind = -1;
            }
            break;
        case 7:
            MapObjectActions[i].state = (MapObjectActions[i].state + 1) & 0x7fff;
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
                    CreateFragmentEffect(TrialMapObjectModels[MapDynamicObjects[target].model],
                        MapActionFragmentBounds, &secondary_velocity, 10, 15);
                }
                if (TerrainCurrentNode) {
                    TerrainCurrentNode->y = 0;
                    TerrainCurrentNode->division = 0;
                    TerrainCurrentNode->material = (unsigned char)MapObjectActionCount | 0x4400;
                }
                MapObjectActions[i].state = 0;
                MapDynamicObjects[target].model = -1;
                MapDynamicObjects[target].kind = -1;
            }
            break;
        case 10:
        case 11:
            MapObjectActions[i].state++;
            if ((MapObjectActions[i].state & 0x7fff) > 150)
                MapObjectActions[i].state = 0;
            break;
        case 12:
        case 13:
            MapObjectActions[i].state++;
            if ((MapObjectActions[i].state & 0x7fff) > 150)
                MapObjectActions[i].state = 0;
            break;
        case 14:
        case 15:
            MapObjectActions[i].state++;
            if ((MapObjectActions[i].state & 0x7fff) > 300)
                MapObjectActions[i].state = 0;
            break;
        case 4:
        case 8:
        case 9:
        case 16:
        case 17:
        case 18:
        case 19:
            break;
        }
    }
}
