#include "trial_editor.h"

void *memset(void *target, int value, unsigned int bytes);

/* The original has an unexplained 96-byte stack reservation. Keep the complete
 * scalar body here until its ordinary compiler layout is understood. */
int ResetTrialMissionPlacements(short reset)
{
    TrialMapCell *cell = &TrialMapLayout[0][0];
    TrialMapPlacement *placements = TrialMapPlacements;
    TrialMapPlacement *placement;
    int count = 0, i;
    unsigned char kind;

    if (reset) {
        for (i = 1023; i >= 0; i--, cell++)
            cell->placement = 255;
        for (i = 0, placement = placements; i < 20; i++, placement++) {
            placement->kind = 255;
            placement->route_count = 1;
            memset(placement->route, 0, sizeof(placement->route));
            placement->row = 0;
            placement->column = 0;
        }
        placements[0].kind = 0;
        placements[0].route_count = 1;
        placements[0].column = 4;
        placements[0].row = 2;
        placements[0].route[0] = 0x88;
    }
    switch (TrialEditorMissionData.header.flags & TRIAL_MISSION_OBJECTIVE_MASK) {
    case TRIAL_OBJECTIVE_REACH:
        placements[1].kind = 0xed;
        count = 1;
        if (reset) {
            placements[1].column = 4;
            placements[1].row = 7;
            placements[1].route_count = 1;
            placements[1].route[0] = 0x88;
        }
        break;
    case TRIAL_OBJECTIVE_ASSASSINATE:
        placements[1].kind =
            TrialEditorActorKinds[TrialEditorMissionData.header.map][9];
        count = 1;
        if (reset) {
            placements[1].column = 4;
            placements[1].row = 7;
            placements[1].route_count = 1;
            placements[1].route[0] = 0x88;
        }
        break;
    case TRIAL_OBJECTIVE_ELIMINATE_ALL:
        count = 1;
        /* Unlike assassination, a kind refresh alone leaves this slot untouched. */
        if (reset) {
            kind = TrialEditorActorKinds[TrialEditorMissionData.header.map][9];
            placements[1].column = 4;
            placements[1].row = 7;
            placements[1].route_count = 1;
            placements[1].route[0] = 0x88;
            placements[1].kind = kind;
        }
        break;
    case TRIAL_OBJECTIVE_ESCORT:
        placements[1].kind =
            TrialEditorActorKinds[TrialEditorMissionData.header.map][1];
        placements[2].kind =
            TrialEditorActorKinds[TrialEditorMissionData.header.map][2];
        count = 2;
        if (reset) {
            placements[1].column = 3;
            placements[1].row = 7;
            placements[1].route_count = 1;
            placements[1].route[0] = 0x88;
            placements[2].column = 6;
            placements[2].row = 7;
            placements[2].route_count = 1;
            placements[2].route[0] = 0x88;
        }
        break;
    case TRIAL_OBJECTIVE_PROTECT:
        placements[1].kind =
            TrialEditorActorKinds[TrialEditorMissionData.header.map][0];
        placements[2].kind =
            TrialEditorActorKinds[TrialEditorMissionData.header.map][3];
        count = 2;
        if (reset) {
            placements[1].column = 3;
            placements[1].row = 7;
            placements[1].route_count = 1;
            placements[1].route[0] = 0x88;
            placements[2].column = 6;
            placements[2].row = 7;
            placements[2].route_count = 1;
            placements[2].route[0] = 0x88;
        }
        break;
    case TRIAL_OBJECTIVE_ESPIONAGE:
        placements[1].kind =
            TrialEditorActorKinds[TrialEditorMissionData.header.map][0];
        placements[2].kind =
            TrialEditorActorKinds[TrialEditorMissionData.header.map][5];
        count = 2;
        if (reset) {
            placements[1].column = 3;
            placements[1].row = 7;
            placements[1].route_count = 1;
            placements[1].route[0] = 0x88;
            placements[2].column = 6;
            placements[2].row = 7;
            placements[2].route_count = 1;
            placements[2].route[0] = 0x88;
        }
        break;
    case TRIAL_OBJECTIVE_RECOVER:
        placements[1].kind =
            TrialEditorActorKinds[TrialEditorMissionData.header.map][6];
        placements[2].kind =
            TrialEditorActorKinds[TrialEditorMissionData.header.map][7];
        placements[3].kind =
            TrialEditorActorKinds[TrialEditorMissionData.header.map][8];
        count = 3;
        if (reset) {
            placements[1].column = 2;
            placements[2].column = 4;
            placements[3].column = 6;
            placements[1].route_count = 1;
            placements[2].route_count = 1;
            placements[3].route_count = 1;
            placements[1].row = 7;
            placements[2].row = 7;
            placements[3].row = 7;
            placements[1].route[0] = 0x88;
            placements[2].route[0] = 0x88;
            placements[3].route[0] = 0x88;
        }
        break;
    }
    return count + 1;
}
