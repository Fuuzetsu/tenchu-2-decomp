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
    {ACTOR_ACTION_READY_DODGE_FORWARD, 1267, 0},
    {ACTOR_ACTION_READY_DODGE_BACKWARD, 1265, 0},
    {ACTOR_ACTION_READY_DODGE_RIGHT, 1268, 0},
    {ACTOR_ACTION_READY_DODGE_LEFT, 1266, 0},
    {ACTOR_ACTION_JUMP_NEUTRAL, 1154, 0},
    {ACTOR_ACTION_LAND, 1155, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 1227, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 1228, 0},
    {ACTOR_ACTION_TAUNT, 1269, 0},
    {ACTOR_ACTION_ATTACK_START, 1263, 0},
    {ACTOR_ACTION_ATTACK_COMBO_2, 1264, 0},
    {ACTOR_ACTION_ATTACK_RIGHT, 1279, 0},
    {ACTOR_ACTION_ATTACK_LEFT, 1280, 0},
    {ACTOR_ACTION_ATTACK_SPECIAL, ACTOR_CLIP_MOTOHIDE_ATTACK_SPECIAL, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 1151, 0},
    {-1, -1, 0},
};

/* Negative registrations between catalog-selected tables. No trial actor
 * definition points into these records; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_motohide_f1[2] = {
    {-1, -1, 0},
    {-1, -1, 0},
};
