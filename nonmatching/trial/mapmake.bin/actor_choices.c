#include "trial_editor.h"

void *memset(void *destination, int value, unsigned int size);

void BuildTrialEditorActorChoices(void)
{
    TrialMapPlacement *placements = TrialEditorMissionData.placements;
    unsigned char *kinds = TrialEditorActorKinds[TrialEditorMissionData.header.map];
    TrialEditorMission *mission = &TrialEditorMissionData;
    short extra;
    short required = ResetTrialMissionPlacements(0);
    int i, j;

    memset(TrialEditorActorChoices, 255, 40);
    extra = 0;
    if ((mission->header.flags & TRIAL_MISSION_OBJECTIVE_MASK) == 2) {
        TrialEditorActorChoices[0].kind = placements[0].kind;
        TrialEditorActorChoices[0].thumbnail =
            FindTrialEditorActorKind(placements[0].kind);
        TrialEditorActorChoices[1].kind = TrialEditorActorKinds[mission->header.map][9];
        TrialEditorActorChoices[1].thumbnail =
            FindTrialEditorActorKind(TrialEditorActorKinds[mission->header.map][9]);
        i = required;
    } else {
        for (i = 0; i < required; i++) {
            TrialEditorActorChoices[i].kind = placements[i].kind;
            TrialEditorActorChoices[i].thumbnail =
                FindTrialEditorActorKind(placements[i].kind);
        }
    }
    if ((TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) == 3 ||
        (TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) == 0 ||
        (TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) == 4 ||
        (TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) == 5 ||
        (TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) == 6)
        extra = -1;
    if (TrialMissionHeaderData.map >= 10 &&
        (TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) == 0)
        extra = 0;

    /* Certain objectives also offer the entry at index nine. Thumbnail zero
     * is reserved, so list entries use their one-based image index. */
    for (j = 0; kinds[extra + j + 10] != 255; j++, i++) {
        TrialEditorActorChoices[i].kind = kinds[extra + j + 10];
        TrialEditorActorChoices[i].thumbnail = j + 11 + extra;
    }
    TrialEditorActorChoiceCount = i;
}
