#include "trial_editor.h"

void GetTrialEditorCursorPosition(VECTOR *position)
{
    position->vx = TrialEditorCursor[0] * TRIAL_MAP_CELL_SIZE - TRIAL_MAP_CENTER_OFFSET_X;
    position->vz = TRIAL_MAP_CENTER_OFFSET_Z - TrialEditorCursor[1] * TRIAL_MAP_CELL_SIZE;
}
