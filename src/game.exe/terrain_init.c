#include "actor.h"
#include "file.h"

void *memset(void *target, int value, unsigned int size);
int sprintf(char *destination, const char *format, ...);

void InitTerrain(short map)
{
    char path[256];
    TerrainMap *terrain;
    TerrainCell *cell;
    int i;

    TerrainAvoidWater = 0;
    memset(ActorCollisions, 0, ACTOR_COLLISION_CAPACITY * sizeof(ActorCollision));
    ActorCollisionCount = 0;
    if (map >= 0)
    {
        if (CurrentSequence == SEQUENCE_AYAME_FINAL_DAWN_FIGHT || CurrentSequence == SEQUENCE_TATSUMARU_URANO_FIGHT)
            sprintf(path, TerrainMap2FileFormat, TerrainStageDirectory, map);
        else if (CurrentSequence == SEQUENCE_TATSUMARU_FINAL_DAWN_FIGHT)
            sprintf(path, TerrainMap3FileFormat, TerrainStageDirectory, map);
        else
            sprintf(path, TerrainMapFileFormat, TerrainStageDirectory, map);
        terrain = LoadFile(path);
        CurrentTerrain = terrain;
        cell = terrain->cells;
        for (i = 0; i < CurrentTerrain->cell_count; i++)
        {
            if (cell[i].nodes)
                cell[i].nodes = (TerrainNode *)((unsigned int)cell[i].nodes + (unsigned int)CurrentTerrain);
        }
    }
}
