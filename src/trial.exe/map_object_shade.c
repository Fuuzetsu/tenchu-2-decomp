#include "trial_map.h"

void ShadeTrialObjectTerrain(int row, int column, int height, short rotation)
{
    int columns[4], rows[4], xs[4], zs[4];
    int i;

    zs[0] = (TRIAL_TERRAIN_CHUNK_SIZE / 2 - row % TRIAL_TERRAIN_CHUNK_SIZE) *
        TRIAL_MAP_CELL_SIZE - TRIAL_MAP_CELL_HALF_SIZE;
    xs[0] = (column % TRIAL_TERRAIN_CHUNK_SIZE - TRIAL_TERRAIN_CHUNK_SIZE / 2) *
        TRIAL_MAP_CELL_SIZE + TRIAL_MAP_CELL_HALF_SIZE;
    rows[0] = row / TRIAL_TERRAIN_CHUNK_SIZE;
    columns[0] = column / TRIAL_TERRAIN_CHUNK_SIZE;
    /* Light four chunks around the object. Preserve the authored edge split
     * at 27, including its asymmetry with the low-edge test at four. */
    if (row < TRIAL_TERRAIN_CHUNK_SIZE / 2 ||
        (row < 27 && row % TRIAL_TERRAIN_CHUNK_SIZE >= TRIAL_TERRAIN_CHUNK_SIZE / 2)) {
        rows[1] = rows[0];
        rows[2] = rows[3] = rows[0] + 1;
        zs[1] = zs[0];
        zs[2] = zs[3] = zs[0] + TRIAL_TERRAIN_CHUNK_WORLD_SIZE;
    } else {
        rows[1] = rows[0];
        rows[2] = rows[3] = rows[0] - 1;
        zs[1] = zs[0];
        zs[2] = zs[3] = zs[0] - TRIAL_TERRAIN_CHUNK_WORLD_SIZE;
    }
    if (column < TRIAL_TERRAIN_CHUNK_SIZE / 2 ||
        (column < 27 && column % TRIAL_TERRAIN_CHUNK_SIZE >= TRIAL_TERRAIN_CHUNK_SIZE / 2)) {
        columns[2] = columns[0];
        columns[1] = columns[3] = columns[0] + 1;
        xs[2] = xs[0];
        xs[1] = xs[3] = xs[0] - TRIAL_TERRAIN_CHUNK_WORLD_SIZE;
    } else {
        columns[2] = columns[0];
        columns[1] = columns[3] = columns[0] - 1;
        xs[2] = xs[0];
        xs[1] = xs[3] = xs[0] + TRIAL_TERRAIN_CHUNK_WORLD_SIZE;
    }
    for (i = 0; i < 4; i++)
        ShadeTrialTerrainModel(rows[i], columns[i], xs[i], height, zs[i], rotation);
}
