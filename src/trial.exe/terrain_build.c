#include "trial_map.h"

void BuildTrialTerrainModels(void)
{
    short row, column;
    short columns, rows;
    ModelInstance *model;

    for (row = 0; row < TRIAL_MAP_ROWS; row++) {
        for (column = 0; column < TRIAL_MAP_COLUMNS; column++)
            UpdateTrialTerrainLighting(column, row, 1);
    }
    TrialTerrainChunkCount = 0;
    columns = rows = TRIAL_TERRAIN_CHUNK_COLUMNS;
    for (row = 0; row < rows; row++) {
        for (column = 0; column < columns; column++) {
            model = BuildTrialTerrainChunk(column * TRIAL_TERRAIN_CHUNK_SIZE, row * TRIAL_TERRAIN_CHUNK_SIZE);
            TrialTerrainChunks[row * columns + column] = model;
            model->root.coord.coord.t[0] += (column * TRIAL_TERRAIN_CHUNK_SIZE -
                (TRIAL_MAP_COLUMNS - TRIAL_TERRAIN_CHUNK_SIZE) / 2) * TRIAL_MAP_CELL_SIZE;
            model->root.coord.coord.t[2] += ((TRIAL_MAP_ROWS - TRIAL_TERRAIN_CHUNK_SIZE) / 2 -
                row * TRIAL_TERRAIN_CHUNK_SIZE) * TRIAL_MAP_CELL_SIZE;
            UpdateModelPart(&model->root);
            TrialTerrainChunkCount++;
        }
    }
}
