#include "trial_editor.h"
#include "model_draw.h"
#include "sdk_sprite.h"
#include "screen_effect.h"

void DrawTrialEditorScene(void)
{
    MATRIX matrix, cursor_matrix;
    short draw_cursor = 0;
    short selected;
    ModelInstance *model = (ModelInstance *)0x1f800000;
    TrialMapCell *cell;
    ModelFace *faces;
    int row, column, i;
    short ground_height, height;

    DrawTrialEditorHUD();
    ModelDrawMode = 0;
    if (TrialEditorMode == TRIAL_EDITOR_TERRAIN)
        DrawTrialEditorTerrainPalette();
    else
        DrawTrialEditorActorPalette();
    if (TrialEditorTerrainChanged) {
        UpdateTrialTerrainLighting(TrialEditorCursor[0], TrialEditorCursor[1], 0);
        TrialEditorTerrainChanged = 0;
    }
    TrialTerrainMergeFaces = 1;
    UpdateTrialEditorVisibleOrigin();
    for (row = 0; row < 11; row++) {
        cell = &TrialMapLayout[row + TrialEditorVisibleOrigin[1]]
                              [TrialEditorVisibleOrigin[0]];
        for (column = 0; column < 11; column++, cell++) {
            selected = TrialEditorCursor[0] == column + TrialEditorVisibleOrigin[0] &&
                       TrialEditorCursor[1] == row + TrialEditorVisibleOrigin[1];
            *model = *TrialTerrainSourceModels[cell->terrain];
            TrialEditorTerrainHeader = *model->header;
            model->header = &TrialEditorTerrainHeader;
            faces = model->header->faces;
            for (i = 0; i < model->header->face_count; i++)
                TrialEditorTerrainFaces[i] = faces[i];
            PrepareTrialTerrainFaces(TrialEditorTerrainFaces,
                column + TrialEditorVisibleOrigin[0], row + TrialEditorVisibleOrigin[1],
                model->header->face_count, TrialEditorTerrainView);
            model->header->faces = TrialEditorTerrainFaces;
            model->parts[0].coord.coord.t[0] =
                ((column + TrialEditorVisibleOrigin[0]) * 2000 - 31000) >> 1;
            model->parts[0].coord.coord.t[2] =
                (31000 - (row + TrialEditorVisibleOrigin[1]) * 2000) >> 1;
            model->parts[0].rotation.vy = cell->terrain_rotation << 10;
            model->root.coord.flg = 0;
            UpdateModelPart(&model->parts[0]);
            ScaleMatrix(&model->parts[0].coord.coord, &TrialEditorPlacementScale);
            TrialEditorDrawModel = *model;
            if (selected) {
                SetModelColors(0, (unsigned char *)TrialEditorFogImageData + 20);
                SetModelColors(1, (unsigned char *)TrialEditorFogImageData + 20);
                GsGetLs(&TrialEditorDrawModel.parts[0].coord, &matrix);
                cursor_matrix = matrix;
                if (ModelDrawMode == 6 || TrialEditorTerrainView == 2 ||
                    ((cell->action & 0x40) && cell->object == 63) ||
                    (cell->action & 0x88))
                    draw_cursor = 1;
            }
            DrawModelInstance(&TrialEditorDrawModel);
            if (cell->object != 63) {
                *model = *TrialMapObjectModels[cell->object];
                model->parts[0].coord.coord.t[0] =
                    ((column + TrialEditorVisibleOrigin[0]) * 2000 - 31000) >> 1;
                model->parts[0].coord.coord.t[2] =
                    (31000 - (row + TrialEditorVisibleOrigin[1]) * 2000) >> 1;
                ModelDrawMode = 1;
                model->parts[0].coord.coord.t[1] = -((cell->heights >> 8) * 500);
                model->parts[0].rotation.vy = cell->object_rotation << 10;
                model->root.coord.flg = 0;
                UpdateModelPart(&model->parts[0]);
                ScaleMatrix(&model->parts[0].coord.coord, &TrialEditorPlacementScale);
                TrialEditorDrawModel = *model;
                DrawModelInstance(&TrialEditorDrawModel);
            }
            if (selected) {
                ground_height = cell->heights >> 8;
                height = ground_height;
                SetModelColors(0, 0);
                SetModelColors(1, 0);
                ModelDrawMode = 3;
                if (cell->object != 63)
                    height = ground_height + (TrialObjectDefinitions[cell->object].heights.packed >> 8);
                /* The last placement model is the spinning cursor marker. */
                *model = *TrialEditorPlacementModels[17];
                model->parts[0].coord.coord.t[0] =
                    ((column + TrialEditorVisibleOrigin[0]) * 2000 - 31000) >> 1;
                {
                    int cosine, cursor_lift, base_y;

                    cosine = rcos(GameTick << 6);
                    base_y = -(height * 500);
                    cursor_lift = ((cosine * 110) >> 12) + 1500;
                    model->parts[0].coord.coord.t[1] = base_y - cursor_lift;
                }
                model->parts[0].coord.coord.t[2] =
                    (31000 - (row + TrialEditorVisibleOrigin[1]) * 2000) >> 1;
                model->parts[0].rotation.vy = (GameTick << 7) & 4095;
                model->root.coord.flg = 0;
                UpdateModelPart(&model->parts[0]);
                *TrialEditorPlacementModels[17] = *model;
                DrawModelInstance(TrialEditorPlacementModels[17]);
            }
            if (cell->placement != 255) {
                ModelDrawMode = 3;
                DrawTrialEditorPlacement(&TrialEditorDrawModel.parts[0], cell);
            }
        }
    }
    if (draw_cursor) {
        GsSetLsMatrix(&cursor_matrix);
        DrawTrialEditorCursor();
    }
    DrawTrialEditorPanels();
}
