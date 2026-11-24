#ifndef TENCHU2_TRIAL_AI_H
#define TENCHU2_TRIAL_AI_H

#include "actor_ai.h"

typedef struct TrialActorWaypoint {
    int x, z;
    short direction, wait;
} TrialActorWaypoint;

typedef struct TrialActorPatrol {
    short index, step;
    TrialActorWaypoint *points;
} TrialActorPatrol;

/* Reviewed prefix of the larger editor mission record. */
typedef struct TrialMissionHeader {
    unsigned char unknown000[0x204];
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
