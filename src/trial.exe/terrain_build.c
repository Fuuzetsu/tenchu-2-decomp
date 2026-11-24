#include "trial_map.h"

void BuildTrialTerrainModels(void)
{
    short row, column;
    short columns, rows;
    ModelInstance *model;

    for (row = 0; row < 32; row++) {
        for (column = 0; column < 32; column++)
            UpdateTrialTerrainLighting(column, row, 1);
    }
    TrialTerrainChunkCount = 0;
    columns = rows = 4;
    for (row = 0; row < rows; row++) {
        for (column = 0; column < columns; column++) {
            model = BuildTrialTerrainChunk(column * 8, row * 8);
            TrialTerrainModels[row * columns + column] = model;
            model->root.coord.coord.t[0] += (column * 8 - 12) * 2000;
            model->root.coord.coord.t[2] += (12 - row * 8) * 2000;
            UpdateModelPart(&model->root);
            TrialTerrainChunkCount++;
        }
    }
}
