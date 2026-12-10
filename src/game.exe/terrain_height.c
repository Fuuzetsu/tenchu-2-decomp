#include "terrain.h"

int GetTerrainHeight(int x, int level, int z, short mode)
{
    TerrainCell *cell;
    TerrainNode *node;
    int flags = 0;
    int index, count, bucket;
    int height;
    short column, row, query_y;
    short dx, dz, width, depth;
    int subcell_x, subcell_z;

    TerrainMaterial = 0;
    x /= TERRAIN_COORDINATE_SCALE;
    z /= TERRAIN_COORDINATE_SCALE;
    query_y = level / TERRAIN_COORDINATE_SCALE;
    level = TERRAIN_MISSING;
    if (TerrainCurrentNode != 0 && mode != TERRAIN_HEIGHT_UNCACHED)
    {
        if (query_y <= TerrainCurrentNode->y +
                       (TerrainCurrentNode->dy > 0 ? TerrainCurrentNode->dy : 0) &&
            TerrainCurrentNode->x1 <= x && x < TerrainCurrentNode->x2 &&
            TerrainCurrentNode->z1 <= z && z < TerrainCurrentNode->z2 &&
            TerrainCurrentNode->coverage_mask == TERRAIN_COVERAGE_FULL)
            flags = 1;
    }

    if (flags)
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
        /* This early miss resets only TerrainMaterial, retaining both node
         * pointers and the previous index. Later misses clear the cache. */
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
        if (query_y > node->y + (node->dy > 0 ? node->dy : 0) ||
            x < node->x1 || x >= node->x2 || z < node->z1 || z >= node->z2)
            continue;
        if (mode == TERRAIN_HEIGHT_BASE)
        {
            level = node->y;
            TerrainMaterial = node->material;
            TerrainCurrentNode = node;
            break;
        }
        dz = z - (unsigned short)node->z1;
        depth = (unsigned short)node->z2 - (unsigned short)node->z1;
        subcell_z = dz * TERRAIN_MASK_AXIS_CELLS / depth;
        dx = x - (unsigned short)node->x1;
        width = (unsigned short)node->x2 - (unsigned short)node->x1;
        subcell_x = dx * TERRAIN_MASK_AXIS_CELLS / width;
        flags = node->material & TERRAIN_SHAPE_MASK;
        if ((node->coverage_mask >> (subcell_z * TERRAIN_MASK_AXIS_CELLS + subcell_x)) & 1)
        {
            height = node->y;
            switch (flags)
            {
            case TERRAIN_SLOPE_X:
                height += dx * node->dy / width;
                break;
            case TERRAIN_SLOPE_Z:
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
        /* A flat hole terminates the search, unlike a masked rectangle. */
        else if (flags == TERRAIN_FLAT)
            break;
    }
    /* LastNode keeps the old or selected node even when this result rejects it. */
    TerrainLastNode = TerrainCurrentNode;
    if (level == TERRAIN_MISSING || (TerrainMaterial & TERRAIN_CLASS_MASK) == TERRAIN_BLOCKER)
    {
        TerrainCurrentNode = 0;
        return TERRAIN_MISSING;
    }
    if (mode == TERRAIN_HEIGHT_RELATIVE)
        level -= query_y;
    return level * TERRAIN_COORDINATE_SCALE;
}
