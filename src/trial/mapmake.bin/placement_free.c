#include "trial_editor.h"

short FindFreeTrialPlacement(void)
{
    int i;

    for (i = 0; i < 20; i++)
        if (TrialEditorMissionData.placements[i].kind == 255)
            return i;
    return -1;
}
