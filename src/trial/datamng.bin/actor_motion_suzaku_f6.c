#include "actor_registry.h"

/* Action, clip identifier and resolved clip cache, including the terminator. */

/* Trial actor kinds: 0xf6. */
MotionRegistry ActorMotions_suzaku_f6[26] = {
    {ACTOR_ACTION_NORMAL_IDLE, 926, 0},
    {ACTOR_ACTION_NORMAL_FORWARD, 927, 0},
    {ACTOR_ACTION_NORMAL_TURN_RIGHT, 928, 0},
    {ACTOR_ACTION_NORMAL_TURN_LEFT, 929, 0},
    {ACTOR_ACTION_READY_IDLE, 930, 0},
    {ACTOR_ACTION_READY_FORWARD, 931, 0},
    {ACTOR_ACTION_READY_BACKWARD, 932, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 933, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 934, 0},
    {0x0111, 935, 0},
    {0x0112, 936, 0},
    {0x0113, 937, 0},
    {0x0114, 938, 0},
    {0x0600, 939, 0},
    {ACTOR_ACTION_LAND, 940, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 941, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 984, 0},
    {ACTOR_ACTION_TAUNT, 942, 0},
    {0x0900, 943, 0},
    {0x0901, 944, 0},
    {0x0904, 945, 0},
    {0x0905, 946, 0},
    {0x0910, 947, 0},
    {0x0915, 948, 0},
    {0x0916, 949, 0},
    {-1, -1, 0},
};

/* Negative registrations between catalog-selected tables. No trial actor
 * definition points into these records; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_suzaku_f6[2] = {
    {-1, -1, 0},
    {-1, -1, 0},
};
