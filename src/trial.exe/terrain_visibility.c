#include "camera.h"
#include "gte_matrix.h"
#include "map_model.h"
#include "model_draw.h"
#include "trial_map.h"

int abs(int value);

void UpdateTrialTerrainVisibility(void)
{
    int row, column, limit, distance;
    ModelInstance *model;
    int dx, dy, dz;
    MATRIX translation;

    /* All sixteen slots are visited regardless of TrialTerrainChunkCount. */
    for (column = 0; column < TRIAL_TERRAIN_CHUNK_COUNT; column++)
        TrialTerrainChunks[column]->header->signature = 0;
    translation.t[0] = translation.t[1] = translation.t[2] = 0;
    LoadGteTranslation(&translation);
    LoadGteRotation(&GsWSMATRIX);
    limit = (ModelDepthLimit << 4) + 15000;
    for (row = 0; row < TRIAL_TERRAIN_CHUNK_ROWS; row++) {
        for (column = 0; column < TRIAL_TERRAIN_CHUNK_COLUMNS; column++) {
            model = TrialTerrainChunks[row * TRIAL_TERRAIN_CHUNK_COLUMNS + column];
            dx = model->root.coord.coord.t[0] - CameraReferenceView.vpx;
            dy = model->root.coord.coord.t[1] - CameraReferenceView.vpy;
            dz = model->root.coord.coord.t[2] - CameraReferenceView.vpz;
            if (abs(dx) <= limit && abs(dy) <= limit && abs(dz) <= limit) {
                distance = GetMapVectorLength(dx, dy, dz);
                if (distance <= limit) {
                    if (distance < 25000) {
                        MapScreenLimitX = 480;
                        MapScreenLimitY = 384;
                    } else if (distance > 32767) {
                        MapScreenLimitX = 213;
                        MapScreenLimitY = 170;
                    } else {
                        distance = ((distance >> 12) & 7) - 2;
                        MapScreenLimitX = TrialTerrainScreenLimits[distance][0];
                        MapScreenLimitY = TrialTerrainScreenLimits[distance][1];
                    }
                    model->header->signature = IsTrialTerrainOnScreen(dx, dy, dz);
                }
            }
        }
    }
}
