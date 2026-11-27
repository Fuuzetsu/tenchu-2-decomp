#include "actor_registry.h"

/* Action, clip identifier and resolved clip cache, including the terminator. */

/* Trial actor kinds: 0xf0. */
MotionRegistry ActorMotions_toda_f0[26] = {
    {ACTOR_ACTION_NORMAL_IDLE, 950, 0},
    {ACTOR_ACTION_NORMAL_FORWARD, 951, 0},
    {ACTOR_ACTION_NORMAL_TURN_RIGHT, 952, 0},
    {ACTOR_ACTION_NORMAL_TURN_LEFT, 953, 0},
    {ACTOR_ACTION_READY_IDLE, 906, 0},
    {ACTOR_ACTION_READY_FORWARD, 907, 0},
    {ACTOR_ACTION_READY_BACKWARD, 908, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 954, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 955, 0},
    {ACTOR_ACTION_READY_DODGE_FORWARD, 956, 0},
    {ACTOR_ACTION_READY_DODGE_BACKWARD, 957, 0},
    {ACTOR_ACTION_READY_DODGE_RIGHT, 958, 0},
    {ACTOR_ACTION_READY_DODGE_LEFT, 959, 0},
    {ACTOR_ACTION_JUMP_NEUTRAL, 909, 0},
    {ACTOR_ACTION_LAND, 960, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 331, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 986, 0},
    {ACTOR_ACTION_TAUNT, 332, 0},
    {ACTOR_ACTION_ATTACK_START, 333, 0},
    {ACTOR_ACTION_ATTACK_COMBO_2, 334, 0},
    {ACTOR_ACTION_ATTACK_COMBO_3, 961, 0},
    {ACTOR_ACTION_ATTACK_RIGHT, 335, 0},
    {ACTOR_ACTION_ATTACK_LEFT, 336, 0},
    {ACTOR_ACTION_ATTACK_FORWARD, 337, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 338, 0},
    {-1, -1, 0},
};

/* Negative registrations between catalog-selected tables. No trial actor
 * definition points into these records; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_toda_f0[1] = {
    {-1, -1, 0},
};
