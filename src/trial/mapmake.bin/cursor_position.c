#include "trial_editor.h"

void GetTrialEditorCursorPosition(VECTOR *position)
{
    position->vx = TrialEditorCursor[0] * 2000 - 31000;
    position->vz = 31000 - TrialEditorCursor[1] * 2000;
}
