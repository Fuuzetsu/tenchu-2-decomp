#include "trial_editor.h"

short FindFreeTrialPlacement(void)
{
    int i;

    for (i = 0; i < TRIAL_MAP_PLACEMENT_COUNT; i++)
        if (TrialEditorMissionData.placements[i].kind == TRIAL_PLACEMENT_UNUSED)
            return i;
    return -1;
}
