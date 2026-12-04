#include "actor_ai.h"

enum { SURROUNDINGS_PROBE_HEIGHT = 2000 };

void SampleActorSurroundings(short distance)
{
    SVECTOR offset;
    short direction;
    int height;

    /* Refresh opposing directions together; the other pair retains its last
     * sample until the next tick parity. */
    if (!(GameTick & 1))
    {
        GetMoveSpeed(&offset, distance, 0, CurrentActorRotation->vy);
        direction = ACTOR_AHEAD;
    }
    else
    {
        GetMoveSpeed(&offset, 0, distance, CurrentActorRotation->vy);
        direction = ACTOR_LEFT;
    }
    height = GetTerrainHeight(CurrentActorPosition->vx + offset.vx,
                              CurrentActorPosition->vy - SURROUNDINGS_PROBE_HEIGHT,
                              CurrentActorPosition->vz + offset.vz,
                              TERRAIN_HEIGHT_RELATIVE);
    if (height == TERRAIN_MISSING)
        CurrentActorThinking->floor_heights[direction] = TERRAIN_MISSING;
    else
        CurrentActorThinking->floor_heights[direction] = height - SURROUNDINGS_PROBE_HEIGHT;
    CurrentActorThinking->floor_materials[direction] = TerrainMaterial;

    height = GetTerrainHeight(CurrentActorPosition->vx - offset.vx,
                              CurrentActorPosition->vy - SURROUNDINGS_PROBE_HEIGHT,
                              CurrentActorPosition->vz - offset.vz,
                              TERRAIN_HEIGHT_RELATIVE);
    if (height == TERRAIN_MISSING)
        CurrentActorThinking->floor_heights[direction + 1] = TERRAIN_MISSING;
    else
        CurrentActorThinking->floor_heights[direction + 1] = height - SURROUNDINGS_PROBE_HEIGHT;
    CurrentActorThinking->floor_materials[direction + 1] = TerrainMaterial;
}
