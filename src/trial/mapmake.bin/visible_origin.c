#include "trial_editor.h"

void UpdateTrialEditorVisibleOrigin(void)
{
    if (TrialEditorCursor[0] < TRIAL_EDITOR_VIEW_SIZE / 2)
        TrialEditorVisibleOrigin[0] = 0;
    else if (TrialEditorCursor[0] >= TRIAL_MAP_COLUMNS - TRIAL_EDITOR_VIEW_SIZE / 2)
        TrialEditorVisibleOrigin[0] = TRIAL_MAP_COLUMNS - TRIAL_EDITOR_VIEW_SIZE;
    else
        TrialEditorVisibleOrigin[0] = TrialEditorCursor[0] - TRIAL_EDITOR_VIEW_SIZE / 2;

    if (TrialEditorCursor[1] < TRIAL_EDITOR_VIEW_SIZE / 2)
        TrialEditorVisibleOrigin[1] = 0;
    else if (TrialEditorCursor[1] >= TRIAL_MAP_ROWS - TRIAL_EDITOR_VIEW_SIZE / 2)
        TrialEditorVisibleOrigin[1] = TRIAL_MAP_ROWS - TRIAL_EDITOR_VIEW_SIZE;
    else
        TrialEditorVisibleOrigin[1] = TrialEditorCursor[1] - TRIAL_EDITOR_VIEW_SIZE / 2;
}
