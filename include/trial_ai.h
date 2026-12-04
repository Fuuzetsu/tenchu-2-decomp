#ifndef TENCHU2_TRIAL_AI_H
#define TENCHU2_TRIAL_AI_H

#include "actor_ai.h"
#include "menu_card.h"

typedef struct TrialActorWaypoint {
    int x, z;
    short direction, wait;
} TrialActorWaypoint;

typedef struct TrialActorPatrol {
    short index, step;
    TrialActorWaypoint *points;
} TrialActorPatrol;

enum TrialMissionOptionFlags {
    TRIAL_MISSION_OBJECTIVE_MASK = 15,
    TRIAL_MISSION_REQUIRE_STEALTH = 16
};

/* Stored low-nibble values, in the Japanese mission-settings menu order.
 * These differ from the campaign's objective numbers. */
enum TrialMissionObjective {
    TRIAL_OBJECTIVE_REACH = 0,
    TRIAL_OBJECTIVE_ASSASSINATE = 1,
    TRIAL_OBJECTIVE_ELIMINATE_ALL = 2,
    TRIAL_OBJECTIVE_ESCORT = 3,
    TRIAL_OBJECTIVE_PROTECT = 4,
    TRIAL_OBJECTIVE_ESPIONAGE = 5,
    TRIAL_OBJECTIVE_RECOVER = 6,
    TRIAL_OBJECTIVE_COUNT = 7
};

/* The protection objective introduces Matsunoshin, waits for the player to
 * approach, turns him toward the player, then waits for his destination. */
enum TrialProtectionState {
    TRIAL_PROTECT_INTRO = 0,
    TRIAL_PROTECT_WAIT_PLAYER = 1,
    TRIAL_PROTECT_FACE_PLAYER = 2,
    TRIAL_PROTECT_WAIT_DESTINATION = 3
};

/* Reviewed prefix of the larger editor mission record. */
typedef struct TrialMissionHeader {
    MenuCardFileHeader card;
    unsigned int file_id;
    short map;
    short flags;
    short character_option; /* Zero retains the selection; otherwise one-based. */
    short time_limit_seconds;
} TrialMissionHeader;

/* Linker alias for TrialEditorMissionData.header, not a separate allocation. */
extern TrialMissionHeader TrialMissionHeaderData;
#define TrialMissionFlags TrialMissionHeaderData.flags
extern short TrialProtectionPhase;
extern short TrialPatrolAngles[];

#endif
