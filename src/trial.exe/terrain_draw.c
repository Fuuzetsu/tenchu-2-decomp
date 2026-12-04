#include "trial_map.h"
#include "model_draw.h"

int rand(void);

void DrawTrialTerrain(void)
{
    ModelInstance **model = TrialTerrainChunks;
    int row, column;

    UpdateTrialTerrainVisibility();
    DrawMapObjects(ModelDepthLimit << 4);
    ModelDrawMode = MODEL_DRAW_TERRAIN_OPAQUE;
    for (row = 0; row < TRIAL_TERRAIN_CHUNK_ROWS; row++) {
        for (column = 0; column < TRIAL_TERRAIN_CHUNK_COLUMNS; column++, model++) {
            if ((*model)->header->signature)
                DrawModelInstance(*model);
        }
    }
    /* Refresh the eight animated colors after drawing, one RNG call each. */
    for (column = 248; column < MODEL_COLOR_COUNT; column++)
        CurrentModelColors[column] = 0xa0c000 | (rand() % 64 + 192);
}
