#include "actor_registry.h"

/* Action, clip identifier and resolved clip cache, including the terminator. */

/* Trial actor kinds: 0xf2. */
MotionRegistry ActorMotions_kagami_f2[27] = {
    {ACTOR_ACTION_NORMAL_IDLE, 1120, 0},
    {ACTOR_ACTION_NORMAL_FORWARD, 1121, 0},
    {ACTOR_ACTION_NORMAL_TURN_RIGHT, 1122, 0},
    {ACTOR_ACTION_NORMAL_TURN_LEFT, 1123, 0},
    {ACTOR_ACTION_READY_IDLE, 1124, 0},
    {ACTOR_ACTION_READY_FORWARD, 1125, 0},
    {ACTOR_ACTION_READY_BACKWARD, 1126, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 1127, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 1128, 0},
    {ACTOR_ACTION_READY_DODGE_FORWARD, 1129, 0},
    {ACTOR_ACTION_READY_DODGE_BACKWARD, 1130, 0},
    {ACTOR_ACTION_READY_DODGE_RIGHT, 1131, 0},
    {ACTOR_ACTION_READY_DODGE_LEFT, 1132, 0},
    {ACTOR_ACTION_JUMP_NEUTRAL, 1133, 0},
    {ACTOR_ACTION_LAND, 1134, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 1135, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 1136, 0},
    {ACTOR_ACTION_TAUNT, 1137, 0},
    {ACTOR_ACTION_ATTACK_START, 1138, 0},
    {ACTOR_ACTION_ATTACK_COMBO_2, 1139, 0},
    {ACTOR_ACTION_ATTACK_COMBO_3, 1140, 0},
    {ACTOR_ACTION_ATTACK_RIGHT, 1141, 0},
    {ACTOR_ACTION_ATTACK_LEFT, 1142, 0},
    {ACTOR_ACTION_ATTACK_FORWARD, 1143, 0},
    {ACTOR_ACTION_ATTACK_SPECIAL, 1144, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 1166, 0},
    {-1, -1, 0},
};

/* Negative registrations between catalog-selected tables. No trial actor
 * definition points into these records; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_kagami_f2[2] = {
    {-1, -1, 0},
    {-1, -1, 0},
};
