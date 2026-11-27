#include "actor_registry.h"

/* Trial story characters have explicit motion registrations.
 * Every table ends at its first negative action; caches start empty. */

/* Trial actor kinds: 0x10. */
MotionRegistry ActorMotions_matushin_10[7] = {
    {ACTOR_ACTION_NORMAL_IDLE, 637, 0},
    {ACTOR_ACTION_NORMAL_FORWARD, 638, 0},
    {ACTOR_ACTION_NORMAL_TURN_RIGHT, 662, 0},
    {ACTOR_ACTION_NORMAL_TURN_LEFT, 662, 0},
    {ACTOR_ACTION_READY_IDLE, 637, 0},
    {ACTOR_ACTION_SUSPICIOUS_NOTICE, 1350, 0},
    {-1, -1, 0},
};

/* Trial actor kinds: 0x11. */
MotionRegistry ActorMotions_kiku_11[6] = {
    {ACTOR_ACTION_NORMAL_IDLE, 1107, 0},
    {ACTOR_ACTION_NORMAL_FORWARD, 1108, 0},
    {ACTOR_ACTION_NORMAL_TURN_RIGHT, 1109, 0},
    {ACTOR_ACTION_NORMAL_TURN_LEFT, 1110, 0},
    {ACTOR_ACTION_READY_IDLE, 1111, 0},
    {-1, -1, 0},
};

/* Trial actor kinds: 0x12. */
MotionRegistry ActorMotions_kei_12[6] = {
    {ACTOR_ACTION_NORMAL_IDLE, 1112, 0},
    {ACTOR_ACTION_NORMAL_FORWARD, 716, 0},
    {ACTOR_ACTION_NORMAL_TURN_RIGHT, 717, 0},
    {ACTOR_ACTION_NORMAL_TURN_LEFT, 1273, 0},
    {ACTOR_ACTION_READY_IDLE, 1113, 0},
    {-1, -1, 0},
};

/* Trial actor kinds: 0x13. */
MotionRegistry ActorMotions_seki_13[2] = {
    {ACTOR_ACTION_NORMAL_IDLE, 637, 0},
    {-1, -1, 0},
};

/* Negative registrations between catalog-selected tables. No trial actor
 * definition points into these records; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_story[2] = {
    {-1, -1, 0},
    {-1, -1, 0},
};
