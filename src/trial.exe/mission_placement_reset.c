#include "trial_editor.h"
#include "trial_patrol.h"

void *memset(void *target, int value, unsigned int bytes);

/* Reset placement tags and reserve the player/objective slots. A refresh
 * changes required kinds without clearing positions or patrols. */
int ResetTrialMissionPlacements(short reset)
{
    TrialMapCell *cell = &TrialMapLayout[0][0];
    TrialMapPlacement *placements = TrialMapPlacements;
    int count = 0, i;
    unsigned char kind;

    if (reset) {
        for (i = 0; i < TRIAL_MAP_ROWS * TRIAL_MAP_COLUMNS; i++, cell++)
            cell->placement = TRIAL_PLACEMENT_UNUSED;
        for (i = 0; i < TRIAL_MAP_PLACEMENT_COUNT; i++) {
            placements[i].kind = TRIAL_PLACEMENT_UNUSED;
            placements[i].route_count = 1;
            memset(placements[i].route, 0, sizeof(placements[i].route));
            placements[i].row = 0;
            placements[i].column = 0;
        }
        placements[0].kind = TRIAL_PLACEMENT_PLAYER;
        placements[0].route_count = 1;
        placements[0].column = 4;
        placements[0].row = 2;
        placements[0].route[0] =
            PackTrialPatrolCommand(0, 2, 0) | TRIAL_PATROL_STATIONARY;
    }
    switch (TrialEditorMissionData.header.flags & TRIAL_MISSION_OBJECTIVE_MASK) {
    case TRIAL_OBJECTIVE_REACH:
        placements[1].kind = TRIAL_PLACEMENT_SHIUNSAI;
        count = 1;
        if (reset) {
            placements[1].column = 4;
            placements[1].row = 7;
            placements[1].route_count = 1;
            placements[1].route[0] =
                PackTrialPatrolCommand(0, 2, 0) | TRIAL_PATROL_STATIONARY;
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
            placements[1].route[0] =
                PackTrialPatrolCommand(0, 2, 0) | TRIAL_PATROL_STATIONARY;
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
            placements[1].route[0] =
                PackTrialPatrolCommand(0, 2, 0) | TRIAL_PATROL_STATIONARY;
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
            placements[1].route[0] =
                PackTrialPatrolCommand(0, 2, 0) | TRIAL_PATROL_STATIONARY;
            placements[2].column = 6;
            placements[2].row = 7;
            placements[2].route_count = 1;
            placements[2].route[0] =
                PackTrialPatrolCommand(0, 2, 0) | TRIAL_PATROL_STATIONARY;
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
            placements[1].route[0] =
                PackTrialPatrolCommand(0, 2, 0) | TRIAL_PATROL_STATIONARY;
            placements[2].column = 6;
            placements[2].row = 7;
            placements[2].route_count = 1;
            placements[2].route[0] =
                PackTrialPatrolCommand(0, 2, 0) | TRIAL_PATROL_STATIONARY;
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
            placements[1].route[0] =
                PackTrialPatrolCommand(0, 2, 0) | TRIAL_PATROL_STATIONARY;
            placements[2].column = 6;
            placements[2].row = 7;
            placements[2].route_count = 1;
            placements[2].route[0] =
                PackTrialPatrolCommand(0, 2, 0) | TRIAL_PATROL_STATIONARY;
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
            placements[1].row = 7;
            placements[1].route_count = 1;
            placements[2].column = 4;
            placements[2].row = 7;
            placements[2].route_count = 1;
            placements[3].column = 6;
            placements[3].row = 7;
            placements[3].route_count = 1;
            placements[1].route[0] =
                PackTrialPatrolCommand(0, 2, 0) | TRIAL_PATROL_STATIONARY;
            placements[2].route[0] =
                PackTrialPatrolCommand(0, 2, 0) | TRIAL_PATROL_STATIONARY;
            placements[3].route[0] =
                PackTrialPatrolCommand(0, 2, 0) | TRIAL_PATROL_STATIONARY;
        }
        break;
    }
    return count + 1;
}
