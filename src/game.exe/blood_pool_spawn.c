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
        switch (node->material & 0xc000)
        {
        case 0x8000:
            pool->rise_x[0] = node->dy;
            pool->rise_z[0] = 0;
            break;
        case 0xc000:
            pool->rise_x[0] = 0;
            pool->rise_z[0] = node->dy;
            break;
        }
        switch (TerrainCurrentNode->material & 0x0f00)
        {
        case 0x0200:
        case 0x0300:
            pool->age[0] = pool->lifetime - 128;
            break;
        }
    }
    return pool;
}
