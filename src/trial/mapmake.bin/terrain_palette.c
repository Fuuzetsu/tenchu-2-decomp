#include "trial_editor.h"
#include "model_draw.h"
#include "sdk_sprite.h"
#include "menu.h"

void DrawTrialEditorTerrainPalette(void)
{
    MATRIX matrix = GsIDMATRIX;
    ModelInstance preview;
    ModelInstance *model = (ModelInstance *)0x1f800000;
    ModelPartHeader *part;
    ModelInstance *draw;
    TrialTerrainGroup *group;
    TrialMapCell *brush;
    int first, index, i;
    int lift = 0;

    TrialEditorPaletteRotation += 32;
    first = TrialEditorTerrainGroupIndex - TrialEditorTerrainColumn;
    if (first < 0)
        first += TrialTerrainGroupCount;
    for (i = 0; i < TRIAL_EDITOR_PALETTE_COLUMNS; i++) {
        draw = &TrialEditorDrawModel;
        index = (first + i) % TrialTerrainGroupCount;
        group = &TrialTerrainGroups[index];
        if (group->kind == TRIAL_TERRAIN_GROUP_OBJECT)
            *model = *TrialMapObjectModels[group->tiles[0]];
        else
            *model = *TrialTerrainSourceModels[group->tiles[0]];
        model->parts[0].coord.coord.t[0] = i * 40 - 60;
        model->parts[0].coord.coord.t[1] = 75;
        model->parts[0].coord.coord.t[2] = 300;
        model->parts[0].rotation.vy = index == TrialEditorTerrainGroupIndex ?
            TrialEditorPaletteRotation : 512;
        model->parts[0].rotation.vx = 300;
        TrialEditorDrawModel = *model;
        ModelVertexBuffer = (ProjectedVertex *)0x1f800000;
        part = &TrialEditorDrawModel.header->parts[0];
        SdkBuildEulerMatrix(&draw->parts[0].rotation, &matrix);
        TransMatrix(&matrix, (VECTOR *)draw->parts[0].coord.coord.t);
        if (group->kind == TRIAL_TERRAIN_GROUP_OBJECT)
            ScaleMatrix(&matrix, &TrialEditorPreviewScale);
        else
            ScaleMatrix(&matrix, &TrialEditorTerrainPaletteScale);
        GsSetLsMatrix(&matrix);
        ProjectModelVertices(part);
        DrawModelFaces(TrialEditorDrawModel.header);
    }
    TrialEditorPaletteCursor->x = TrialEditorTerrainColumn * 40 - 63;
    DrawSprite(TrialEditorPaletteCursor, 78);
    index = 0;
    for (i = 0; i < TrialEditorTerrainGroupIndex; i++) {
        while (TrialEditorTerrainLabels[index])
            index++;
        index += 3;
    }
    DrawMenuText(TrialEditorTerrainLabels + index, -80, 106);

    brush = &TrialEditorTerrainBrush;
    if (brush->action & TRIAL_TERRAIN_OBJECT_BRUSH) {
        preview = *TrialMapObjectModels[
            TrialTerrainGroups[brush->terrain_group].tiles[0]];
        index = GetTrialEditorHeightIndex(TrialObjectDefinitions[
            TrialTerrainGroups[brush->terrain_group].tiles[0]].heights.packed);
        TrialEditorHeightIcons[index]->y = -53;
        DrawSprite(TrialEditorHeightIcons[index], 5);
        TrialEditorHeightBackdrop->y = -53;
        TrialEditorHeightBackdrop->r = 80;
        TrialEditorHeightBackdrop->g = 72;
        TrialEditorHeightBackdrop->b = 40;
        DrawSprite(TrialEditorHeightBackdrop, 6);
    } else {
        preview = *TrialTerrainSourceModels[
            TrialTerrainGroups[brush->terrain_group].tiles[brush->terrain_variant]];
        for (i = 0; i < TrialTerrainGroups[brush->terrain_group].count; i++) {
            index = GetTrialEditorHeightIndex(TrialTerrainDefinitions[
                TrialTerrainGroups[brush->terrain_group].tiles[i]].heights);
            if (index >= 6 && brush->action != TRIAL_TERRAIN_PIT) {
                TrialEditorHeightBackdrop->r = 68;
                TrialEditorHeightBackdrop->g = 66;
                TrialEditorHeightBackdrop->b = 97;
                TrialEditorHeightIcons[index]->y = -53 + i * 11;
                TrialEditorHeightBackdrop->y = -53 + i * 11;
            } else {
                int next;
                TrialEditorHeightIcons[index]->y =
                    (TrialTerrainGroups[brush->terrain_group].count - (next = i + 1)) * 11 - 53;
                TrialEditorHeightBackdrop->r = 80;
                TrialEditorHeightBackdrop->g = 72;
                TrialEditorHeightBackdrop->b = 40;
                TrialEditorHeightBackdrop->y =
                    (TrialTerrainGroups[brush->terrain_group].count - next) * 11 - 53;
            }
            DrawSprite(TrialEditorHeightIcons[index], 5);
            DrawSprite(TrialEditorHeightBackdrop, 6);
        }
    }
    preview.parts[0].coord.coord.t[0] = -130;
    preview.parts[0].coord.coord.t[2] = 300;
    preview.parts[0].rotation.vy = TrialEditorRotation.vy +
        ((brush->action & TRIAL_TERRAIN_OBJECT_BRUSH ? brush->object_rotation :
          brush->terrain_rotation) << 10) - 128;
    if (brush->action & TRIAL_TERRAIN_OBJECT_BRUSH)
        lift = 0;
    else if (brush->action & 0x408)
        lift = brush->terrain_variant * 10 + 16;
    else if (brush->action & 0x30)
        lift = 20;
    else if (brush->action & 0xc0)
        lift = 60;
    preview.parts[0].coord.coord.t[1] = 95 - lift;
    ModelVertexBuffer = (ProjectedVertex *)0x1f800000;
    part = &preview.header->parts[0];
    SdkBuildEulerMatrix(&preview.parts[0].rotation, &matrix);
    TransMatrix(&matrix, (VECTOR *)preview.parts[0].coord.coord.t);
    if (brush->action & TRIAL_TERRAIN_OBJECT_BRUSH) {
        /* The packed high byte is editor_height, in whole terrain levels. */
        if ((short)(TrialObjectDefinitions[TrialTerrainGroups[brush->terrain_group].tiles[0]]
                .heights.packed >> 8) < 5)
            ScaleMatrix(&matrix, &TrialEditorLowObjectPreviewScale);
        else
            ScaleMatrix(&matrix, &TrialEditorPreviewScale);
    } else if (brush->action & 0x30)
        ScaleMatrix(&matrix, &TrialEditorTerrainPaletteScale);
    else
        ScaleMatrix(&matrix, &TrialEditorPreviewScale);
    GsSetLsMatrix(&matrix);
    ProjectModelVertices(part);
    DrawModelFaces(preview.header);
}
