#include "trial_editor.h"

short FindTrialPlacementKind(unsigned char kind)
{
    int i;
    short missing = -1;

    for (i = 0; i < TRIAL_MAP_PLACEMENT_COUNT; i++)
        if (TrialEditorMissionData.placements[i].kind == kind)
            return i;
    return missing;
}
