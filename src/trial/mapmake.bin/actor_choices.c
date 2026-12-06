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

    memset(TrialEditorActorChoices, TRIAL_PLACEMENT_UNUSED, sizeof(TrialEditorActorChoices));
    extra = 0;
    if ((mission->header.flags & TRIAL_MISSION_OBJECTIVE_MASK) == TRIAL_OBJECTIVE_ELIMINATE_ALL) {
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
    if ((TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) == TRIAL_OBJECTIVE_ESCORT)
        extra = -1;
    else if ((TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) == TRIAL_OBJECTIVE_REACH)
        extra = -1;
    else if ((TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) == TRIAL_OBJECTIVE_PROTECT)
        extra = -1;
    else if ((TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) == TRIAL_OBJECTIVE_ESPIONAGE)
        extra = -1;
    else if ((TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) == TRIAL_OBJECTIVE_RECOVER)
        extra = -1;
    if (TrialMissionHeaderData.map >= TRIAL_MAP_WESTERN_CASTLE &&
        (TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) == TRIAL_OBJECTIVE_REACH)
        extra = 0;

    /* Certain objectives also offer the entry at index nine. Thumbnail zero
     * is reserved, so list entries use their one-based image index. */
    for (j = 0; kinds[extra + j + 10] != TRIAL_PLACEMENT_UNUSED; j++, i++) {
        TrialEditorActorChoices[i].kind = kinds[extra + j + 10];
        TrialEditorActorChoices[i].thumbnail = j + 11 + extra;
    }
    TrialEditorActorChoiceCount = i;
}
