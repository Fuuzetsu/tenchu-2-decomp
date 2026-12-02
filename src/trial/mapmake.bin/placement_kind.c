#include "trial_editor.h"

short FindTrialPlacementKind(unsigned char kind)
{
    int i;
    short missing = -1;

    for (i = 0; i < 20; i++)
        if (TrialEditorMissionData.placements[i].kind == kind)
            return i;
    return missing;
}
