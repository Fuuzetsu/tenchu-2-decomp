#include "trial_editor.h"

unsigned char FindTrialEditorActorKind(unsigned char kind)
{
    int i;
    unsigned char found;
    unsigned char *kinds;

    if (kind == TRIAL_PLACEMENT_PLAYER)
        return 0;
    found = 0;
    kinds = TrialEditorActorKinds[TrialMissionHeaderData.map];
    for (i = 0; kinds[i] != TRIAL_PLACEMENT_UNUSED; i++)
        if (kinds[i] == kind) {
            found = i;
            break;
        }
    /* A missing kind retains zero and returns one, like the first list entry. */
    return found + 1;
}
