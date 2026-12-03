#include "trial_editor.h"

void *memset(void *target, int value, unsigned int bytes);

typedef union TrialPatrolCommand {
    signed char packed;
    struct {
        unsigned char direction : 2;
        unsigned char facing : 2;
        unsigned char wait : 3;
        unsigned char stationary : 1;
    } bits;
} TrialPatrolCommand;

/* Bit 7 tags a stationary/facing command; the payload is a signed byte. */
enum { TRIAL_PATROL_STATIONARY = -128 };

static inline int PackTrialPatrolCommand(unsigned char direction,
                                       unsigned char facing,
                                       unsigned char wait)
{
    TrialPatrolCommand command;
    command.bits.direction = direction;
    command.bits.facing = facing;
    command.bits.wait = wait;
    command.bits.stationary = 0;
    return command.packed;
}

/* Reset placement tags and reserve the player/objective slots. A refresh
 * changes required kinds without clearing positions or patrols. */
int ResetTrialMissionPlacements(short reset)
{
    TrialMapCell *cell = &TrialMapLayout[0][0];
    TrialMapPlacement *placements = TrialMapPlacements;
    int count = 0, i;
    unsigned char kind;

    if (reset) {
        for (i = 0; i < 1024; i++, cell++)
            cell->placement = 255;
        for (i = 0; i < 20; i++) {
            placements[i].kind = 255;
            placements[i].route_count = 1;
            memset(placements[i].route, 0, sizeof(placements[i].route));
            placements[i].row = 0;
            placements[i].column = 0;
        }
        placements[0].kind = 0;
        placements[0].route_count = 1;
        placements[0].column = 4;
        placements[0].row = 2;
        placements[0].route[0] =
            PackTrialPatrolCommand(0, 2, 0) | TRIAL_PATROL_STATIONARY;
    }
    switch (TrialEditorMissionData.header.flags & TRIAL_MISSION_OBJECTIVE_MASK) {
    case TRIAL_OBJECTIVE_REACH:
        placements[1].kind = 0xed;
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
