#include "trial_editor.h"
#include "trial_patrol.h"
#include "model_draw.h"
#include "sdk_sprite.h"

void DrawTrialEditorPlacement(ModelPart *part, TrialMapCell *cell)
{
    ModelInstance *model = (ModelInstance *)0x1f800000;
    unsigned char kind = TrialEditorMissionData.placements[cell->placement].kind;
    int i;

    if (TrialEditorMode == TRIAL_EDITOR_PATROLS &&
        cell->placement != TrialEditorPatrolPlacement &&
        kind != TRIAL_PLACEMENT_KEI && kind != TRIAL_PLACEMENT_SEKIYA)
        return;
    /* The named catalog has no kind-255 terminator. Retain the original search
     * and its unchecked category access if the requested kind is absent. */
    for (i = 0; TrialEditorActorDescriptions[i].kind != TRIAL_PLACEMENT_UNUSED; i++)
        if (TrialEditorActorDescriptions[i].kind == kind)
            break;
    *model = *TrialEditorPlacementModels[TrialEditorActorDescriptions[i].category];
    model->parts[0] = *part;
    model->parts[0].coord.coord.t[0] = part->coord.coord.t[0];
    if (cell->action & TRIAL_TERRAIN_UNDERGROUND)
        model->parts[0].coord.coord.t[1] = (cell->heights & 255) * 500;
    else
        model->parts[0].coord.coord.t[1] = -((cell->heights >> 8) * 500);
    model->parts[0].coord.coord.t[2] = part->coord.coord.t[2];
    model->parts[0].rotation.vy =
        ((TrialEditorMissionData.placements[cell->placement].route[0] & TRIAL_PATROL_FACING_MASK) << 8) + 2048;
    model->root.coord.flg = 0;
    UpdateModelPart(&model->parts[0]);
    if (kind != TRIAL_PLACEMENT_DOCUMENT)
        ScaleMatrix(&model->parts[0].coord.coord, &TrialEditorPlacementScale);
    else
        ScaleMatrix(&model->parts[0].coord.coord, &TrialEditorDocumentScale);
    TrialEditorDrawModel = *model;
    DrawModelInstance(&TrialEditorDrawModel);
}
