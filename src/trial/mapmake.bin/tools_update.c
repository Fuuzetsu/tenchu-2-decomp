#include "trial_editor.h"

short UpdateTrialEditorTools(void)
{
    TrialMapCell *cell;
    short result;

    cell = &TrialMapLayout[TrialEditorCursor[1]][TrialEditorCursor[0]];
    result = ControlTrialEditorTools(cell);
    cell = &TrialMapLayout[TrialEditorCursor[1]][TrialEditorCursor[0]];
    DrawTrialEditorScene();
    if (TrialEditorMode == TRIAL_EDITOR_ACTORS) {
        if (cell->placement != TRIAL_MAP_NO_PLACEMENT) {
            if (TrialEditorPatrolPreviewDirection == 0) {
                TrialEditorPatrolPreviewDirection = 1;
                TrialEditorPatrolPreviewStep = 0;
            }
            DrawTrialEditorPatrol(0);
        } else {
            TrialEditorPatrolPreviewDirection = 0;
            TrialEditorPatrolPreviewStep = 0;
        }
    } else if (TrialEditorMode == TRIAL_EDITOR_PATROLS)
        DrawTrialEditorPatrol(1);
    return result;
}
