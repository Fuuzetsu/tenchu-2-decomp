#include "trial_editor.h"

unsigned char FindTrialEditorActorKind(unsigned char kind)
{
    int i;
    unsigned char found;
    unsigned char *kinds;

    if (kind == 0)
        return 0;
    found = 0;
    kinds = TrialEditorActorKinds[TrialMissionHeaderData.map];
    for (i = 0; kinds[i] != 255; i++)
        if (kinds[i] == kind) {
            found = i;
            break;
        }
    /* A missing kind retains zero and returns one, like the first list entry. */
    return found + 1;
}
