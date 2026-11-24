#include "trial_editor.h"

/* Complete 800ce1ec..800ce234 search. The failure-return tail is eight bytes
 * shorter than retail; this body is excluded from exact C coverage. */
short FindTrialPlacementKind(unsigned char kind)
{
    int i;

    for (i = 0; i < 20; i++)
        if (TrialEditorMissionData.placements[i].kind == kind)
            return i;
    return -1;
}
