#include "trial_map.h"
#include "model_draw.h"

int rand(void);

void DrawTrialTerrain(void)
{
    ModelInstance **model = TrialTerrainModels;
    int row, column;

    UpdateTrialTerrainVisibility();
    DrawMapObjects(ModelDepthLimit << 4);
    ModelDrawMode = MODEL_DRAW_TERRAIN_OPAQUE;
    for (row = 0; row < 4; row++) {
        for (column = 0; column < 4; column++, model++) {
            if ((*model)->header->signature)
                DrawModelInstance(*model);
        }
    }
    for (column = 248; column < 256; column++)
        CurrentModelColors[column] = 0xa0c000 | (rand() % 64 + 192);
}
