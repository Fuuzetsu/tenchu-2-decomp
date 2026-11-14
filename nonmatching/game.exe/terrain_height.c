#include "terrain.h"

int GetTerrainHeight(int x, int level, int z, short mode)
{
    TerrainCell *cell;
    TerrainNode *node;
    int cached = 0;
    int index, count, bucket;
    int height, slope;
    short column, row, query_y;
    short dx, dz, width, depth;
    int division_x, division_z;

    TerrainMaterial = 0;
    x /= 10;
    z /= 10;
    query_y = level / 10;
    level = TERRAIN_MISSING;
    if (TerrainCurrentNode != 0 && mode != TERRAIN_HEIGHT_UNCACHED)
    {
        if (query_y <= TerrainCurrentNode->y +
                       (TerrainCurrentNode->dy > 0 ? TerrainCurrentNode->dy : 0) &&
            TerrainCurrentNode->x1 <= x && x < TerrainCurrentNode->x2 &&
            TerrainCurrentNode->z1 <= z && z < TerrainCurrentNode->z2 &&
            TerrainCurrentNode->division == -1)
            cached = 1;
    }

    if (cached)
    {
        index = 0;
        count = 1;
        node = TerrainCurrentNode;
    }
    else
    {
        row = (z - CurrentTerrain->origin_z) / CurrentTerrain->cell_size;
        column = (x - CurrentTerrain->origin_x) / CurrentTerrain->cell_size;
        index = row * CurrentTerrain->columns + column;
        cell = &CurrentTerrain->cells[index];
        if (index < 0 || index >= CurrentTerrain->cell_count ||
            cell->nodes == 0 || cell->maximum < query_y)
            return TERRAIN_MISSING;
        for (bucket = 3; bucket > 0; bucket--)
            if (cell->minimum + (cell->maximum - cell->minimum) * bucket / 4 <= query_y)
                break;
        index = bucket != 0 ? cell->starts[bucket - 1] : 0;
        count = cell->count;
        node = &cell->nodes[index];
    }
    for (; index < count; index++, node++)
    {
        if (query_y <= (node->dy > 0 ? node->dy : 0) + node->y &&
            node->x1 <= x && x < node->x2 && node->z1 <= z && z < node->z2)
        {
            if (mode == TERRAIN_HEIGHT_BASE)
            {
                level = node->y;
                TerrainMaterial = node->material;
                TerrainCurrentNode = node;
                break;
            }
            dz = z - (unsigned short)node->z1;
            depth = (unsigned short)node->z2 - (unsigned short)node->z1;
            division_z = dz * 4 / depth;
            dx = x - (unsigned short)node->x1;
            width = (unsigned short)node->x2 - (unsigned short)node->x1;
            division_x = dx * 4 / width;
            slope = node->material & 0xc000;
            if ((node->division >> (division_z * 4 + division_x)) & 1)
            {
                height = node->y;
                switch (slope)
                {
                case 0x8000:
                    height += dx * node->dy / width;
                    break;
                case 0xc000:
                    height += dz * node->dy / depth;
                    break;
                }
                if (query_y <= height)
                {
                    TerrainMaterial = node->material;
                    TerrainCurrentNode = node;
                    TerrainNodeIndex = index;
                    level = height;
                    break;
                }
            }
            else if (slope == 0)
                break;
        }
    }
    TerrainLastNode = TerrainCurrentNode;
    if (level == TERRAIN_MISSING || (TerrainMaterial & 0xf00) == 0x100)
    {
        TerrainCurrentNode = 0;
        return TERRAIN_MISSING;
    }
    if (mode == TERRAIN_HEIGHT_RELATIVE)
        level -= query_y;
    return level * 10;
}
