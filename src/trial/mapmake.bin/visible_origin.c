#include "trial_editor.h"

void UpdateTrialEditorVisibleOrigin(void)
{
    if (TrialEditorCursor[0] < 5)
        TrialEditorVisibleOrigin[0] = 0;
    else if (TrialEditorCursor[0] >= 27)
        TrialEditorVisibleOrigin[0] = 21;
    else
        TrialEditorVisibleOrigin[0] = TrialEditorCursor[0] - 5;

    if (TrialEditorCursor[1] < 5)
        TrialEditorVisibleOrigin[1] = 0;
    else if (TrialEditorCursor[1] >= 27)
        TrialEditorVisibleOrigin[1] = 21;
    else
        TrialEditorVisibleOrigin[1] = TrialEditorCursor[1] - 5;
}
