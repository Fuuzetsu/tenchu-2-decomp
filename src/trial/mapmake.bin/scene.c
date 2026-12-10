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
    ModelDrawMode = MODEL_DRAW_TEXTURED;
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
    for (row = 0; row < TRIAL_EDITOR_VIEW_SIZE; row++) {
        cell = &TrialMapLayout[row + TrialEditorVisibleOrigin[1]]
                              [TrialEditorVisibleOrigin[0]];
        for (column = 0; column < TRIAL_EDITOR_VIEW_SIZE; column++, cell++) {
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
                ((column + TrialEditorVisibleOrigin[0]) * TRIAL_MAP_CELL_SIZE -
                 TRIAL_MAP_CENTER_OFFSET_X) >> TRIAL_EDITOR_WORLD_SCALE_SHIFT;
            model->parts[0].coord.coord.t[2] =
                (TRIAL_MAP_CENTER_OFFSET_Z -
                 (row + TrialEditorVisibleOrigin[1]) * TRIAL_MAP_CELL_SIZE) >> TRIAL_EDITOR_WORLD_SCALE_SHIFT;
            model->parts[0].rotation.vy = cell->terrain_rotation << 10;
            model->root.coord.flg = 0;
            UpdateModelPart(&model->parts[0]);
            ScaleMatrix(&model->parts[0].coord.coord, &TrialEditorPlacementScale);
            TrialEditorDrawModel = *model;
            if (selected) {
                SetModelColors(MODEL_COLOR_OBJECTS,
                               (unsigned char *)TrialEditorFogImageData + MODEL_COLOR_TIM_RGB_OFFSET);
                SetModelColors(MODEL_COLOR_WORLD,
                               (unsigned char *)TrialEditorFogImageData + MODEL_COLOR_TIM_RGB_OFFSET);
                GsGetLs(&TrialEditorDrawModel.parts[0].coord, &matrix);
                cursor_matrix = matrix;
                if (ModelDrawMode == MODEL_DRAW_WIREFRAME || TrialEditorTerrainView == TRIAL_TERRAIN_VIEW_HIDE_RAISED ||
                    ((cell->action & TRIAL_TERRAIN_PIT) && cell->object == TRIAL_MAP_NO_OBJECT) ||
                    (cell->action & (TRIAL_TERRAIN_WATER | TRIAL_TERRAIN_WHIRLPOOL)))
                    draw_cursor = 1;
            }
            DrawModelInstance(&TrialEditorDrawModel);
            if (cell->object != TRIAL_MAP_NO_OBJECT) {
                *model = *TrialMapObjectModels[cell->object];
                model->parts[0].coord.coord.t[0] =
                    ((column + TrialEditorVisibleOrigin[0]) * TRIAL_MAP_CELL_SIZE -
                     TRIAL_MAP_CENTER_OFFSET_X) >> TRIAL_EDITOR_WORLD_SCALE_SHIFT;
                model->parts[0].coord.coord.t[2] =
                    (TRIAL_MAP_CENTER_OFFSET_Z -
                     (row + TrialEditorVisibleOrigin[1]) * TRIAL_MAP_CELL_SIZE) >> TRIAL_EDITOR_WORLD_SCALE_SHIFT;
                ModelDrawMode = MODEL_DRAW_FADED;
                model->parts[0].coord.coord.t[1] = -((cell->heights >> 8) * TRIAL_EDITOR_HEIGHT_STEP);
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
                SetModelColors(MODEL_COLOR_OBJECTS, 0);
                SetModelColors(MODEL_COLOR_WORLD, 0);
                ModelDrawMode = MODEL_DRAW_TERRAIN_OPAQUE;
                /* The packed high byte is the object's editor_height. */
                if (cell->object != TRIAL_MAP_NO_OBJECT)
                    height = ground_height + (TrialObjectDefinitions[cell->object].heights.packed >> 8);
                /* The last placement model is the spinning cursor marker. */
                *model = *TrialEditorPlacementModels[TRIAL_EDITOR_CURSOR_MODEL];
                model->parts[0].coord.coord.t[0] =
                    ((column + TrialEditorVisibleOrigin[0]) * TRIAL_MAP_CELL_SIZE -
                     TRIAL_MAP_CENTER_OFFSET_X) >> TRIAL_EDITOR_WORLD_SCALE_SHIFT;
                {
                    int cosine, cursor_lift, base_y;

                    cosine = rcos(GameTick << 6);
                    base_y = -(height * TRIAL_EDITOR_HEIGHT_STEP);
                    cursor_lift = ((cosine * 110) >> 12) + 1500;
                    model->parts[0].coord.coord.t[1] = base_y - cursor_lift;
                }
                model->parts[0].coord.coord.t[2] =
                    (TRIAL_MAP_CENTER_OFFSET_Z -
                     (row + TrialEditorVisibleOrigin[1]) * TRIAL_MAP_CELL_SIZE) >> TRIAL_EDITOR_WORLD_SCALE_SHIFT;
                model->parts[0].rotation.vy = (GameTick << 7) & 4095;
                model->root.coord.flg = 0;
                UpdateModelPart(&model->parts[0]);
                *TrialEditorPlacementModels[TRIAL_EDITOR_CURSOR_MODEL] = *model;
                DrawModelInstance(TrialEditorPlacementModels[TRIAL_EDITOR_CURSOR_MODEL]);
            }
            if (cell->placement != TRIAL_MAP_NO_PLACEMENT) {
                ModelDrawMode = MODEL_DRAW_TERRAIN_OPAQUE;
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
