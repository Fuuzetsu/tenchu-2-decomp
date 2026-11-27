#include "actor_registry.h"

/* Action, clip identifier and resolved clip cache, including the terminator. */

/* Trial actor kinds: 0xf1. */
MotionRegistry ActorMotions_motohide_f1[25] = {
    {ACTOR_ACTION_NORMAL_IDLE, 637, 0},
    {ACTOR_ACTION_NORMAL_FORWARD, 638, 0},
    {ACTOR_ACTION_NORMAL_TURN_RIGHT, 1169, 0},
    {ACTOR_ACTION_NORMAL_TURN_LEFT, 1170, 0},
    {ACTOR_ACTION_READY_IDLE, 1146, 0},
    {ACTOR_ACTION_READY_FORWARD, 1147, 0},
    {ACTOR_ACTION_READY_BACKWARD, 1148, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 1149, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 1150, 0},
    {0x0111, 1267, 0},
    {0x0112, 1265, 0},
    {0x0113, 1268, 0},
    {0x0114, 1266, 0},
    {0x0600, 1154, 0},
    {ACTOR_ACTION_LAND, 1155, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 1227, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 1228, 0},
    {ACTOR_ACTION_TAUNT, 1269, 0},
    {0x0900, 1263, 0},
    {0x0901, 1264, 0},
    {0x0907, 1279, 0},
    {0x090a, 1280, 0},
    {0x0915, 1167, 0},
    {0x0916, 1151, 0},
    {-1, -1, 0},
};

/* Negative registrations between catalog-selected tables. No trial actor
 * definition points into these records; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_motohide_f1[2] = {
    {-1, -1, 0},
    {-1, -1, 0},
};
