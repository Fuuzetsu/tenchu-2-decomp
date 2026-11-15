#include "actor_ai.h"

void SampleActorSurroundings(short distance)
{
    SVECTOR offset;
    short direction;
    int height;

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
                              CurrentActorPosition->vy - 2000,
                              CurrentActorPosition->vz + offset.vz,
                              TERRAIN_HEIGHT_RELATIVE);
    if (height == TERRAIN_MISSING)
        CurrentActorThinking->floor_heights[direction] = TERRAIN_MISSING;
    else
        CurrentActorThinking->floor_heights[direction] = height - 2000;
    CurrentActorThinking->floor_materials[direction] = TerrainMaterial;

    height = GetTerrainHeight(CurrentActorPosition->vx - offset.vx,
                              CurrentActorPosition->vy - 2000,
                              CurrentActorPosition->vz - offset.vz,
                              TERRAIN_HEIGHT_RELATIVE);
    if (height == TERRAIN_MISSING)
        CurrentActorThinking->floor_heights[direction + 1] = TERRAIN_MISSING;
    else
        CurrentActorThinking->floor_heights[direction + 1] = height - 2000;
    CurrentActorThinking->floor_materials[direction + 1] = TerrainMaterial;
}
