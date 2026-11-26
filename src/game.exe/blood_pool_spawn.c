#include "effect.h"
#include "terrain.h"

SurfaceEffect *SpawnBloodPool(VECTOR *position)
{
    SurfaceEffect *pool = CreateBloodPool();
    TerrainNode *node;
    int height;

    pool->parent = 0;
    pool->position[0] = *position;
    pool->age[0] = 0;
    pool->lifetime = 300;
    height = GetTerrainHeight(position->vx, position->vy, position->vz,
                              TERRAIN_HEIGHT_SURFACE);
    if (height == TERRAIN_MISSING)
    {
        pool->position[0].vy = position->vy;
        pool->rise_x[0] = 0;
        pool->rise_z[0] = 0;
        pool->width[0] = 1;
        pool->depth[0] = 1;
    }
    else
    {
        node = TerrainCurrentNode;
        pool->position[0].vy = height;
        pool->width[0] = node->x2 - node->x1;
        pool->depth[0] = node->z2 - node->z1;
        switch (node->material & TERRAIN_SHAPE_MASK)
        {
        case TERRAIN_SLOPE_X:
            pool->rise_x[0] = node->dy;
            pool->rise_z[0] = 0;
            break;
        case TERRAIN_SLOPE_Z:
            pool->rise_x[0] = 0;
            pool->rise_z[0] = node->dy;
            break;
        }
        switch (TerrainCurrentNode->material & TERRAIN_CLASS_MASK)
        {
        case TERRAIN_WATER:
        case TERRAIN_SUBMERGED:
            pool->age[0] = pool->lifetime - 128;
            break;
        }
    }
    return pool;
}
