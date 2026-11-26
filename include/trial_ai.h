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

/* Reviewed prefix of the larger editor mission record. */
typedef struct TrialMissionHeader {
    MenuCardFileHeader card;
    unsigned int file_id;
    short map;
    unsigned short flags;
    short character_option; /* Zero retains the selection; otherwise one-based. */
    short time_limit_seconds;
} TrialMissionHeader;

extern TrialMissionHeader TrialMissionHeaderData;
#define TrialMissionFlags TrialMissionHeaderData.flags
extern short TrialEscortState;
extern short TrialPatrolAngles[];

#endif
