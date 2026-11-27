#include "actor_registry.h"

/* Action, clip identifier and resolved clip cache, including the terminator. */

/* Trial actor kinds: 0xe1. */
MotionRegistry ActorMotions_boron_e1[24] = {
    {ACTOR_ACTION_NORMAL_IDLE, 296, 0},
    {ACTOR_ACTION_NORMAL_FORWARD, 899, 0},
    {ACTOR_ACTION_NORMAL_TURN_RIGHT, 297, 0},
    {ACTOR_ACTION_NORMAL_TURN_LEFT, 298, 0},
    {ACTOR_ACTION_READY_IDLE, 299, 0},
    {ACTOR_ACTION_READY_FORWARD, 300, 0},
    {ACTOR_ACTION_READY_BACKWARD, 900, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 901, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 902, 0},
    {ACTOR_ACTION_READY_DODGE_FORWARD, 301, 0},
    {ACTOR_ACTION_READY_DODGE_BACKWARD, 903, 0},
    {ACTOR_ACTION_READY_DODGE_RIGHT, 302, 0},
    {ACTOR_ACTION_READY_DODGE_LEFT, 303, 0},
    {ACTOR_ACTION_JUMP_NEUTRAL, 304, 0},
    {ACTOR_ACTION_LAND, 305, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 306, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 985, 0},
    {ACTOR_ACTION_TAUNT, 307, 0},
    {ACTOR_ACTION_ATTACK_START, 308, 0},
    {ACTOR_ACTION_ATTACK_COMBO_2, 309, 0},
    {ACTOR_ACTION_ATTACK_COMBO_3, 904, 0},
    {ACTOR_ACTION_ATTACK_SPECIAL, 905, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 310, 0},
    {-1, -1, 0},
};

/* Negative registrations between catalog-selected tables. No trial actor
 * definition points into these records; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_boron_e1[1] = {
    {-1, -1, 0},
};
