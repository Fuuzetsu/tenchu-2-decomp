#include "actor_registry.h"

/* Action, clip identifier and resolved clip cache, including the terminator. */

/* Trial actor kinds: 0xe4. */
MotionRegistry ActorMotions_byakko_e4[26] = {
    {ACTOR_ACTION_NORMAL_IDLE, 215, 0},
    {ACTOR_ACTION_NORMAL_FORWARD, 216, 0},
    {ACTOR_ACTION_NORMAL_TURN_RIGHT, 217, 0},
    {ACTOR_ACTION_NORMAL_TURN_LEFT, 218, 0},
    {ACTOR_ACTION_READY_IDLE, 219, 0},
    {ACTOR_ACTION_READY_FORWARD, 220, 0},
    {ACTOR_ACTION_READY_BACKWARD, 221, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 222, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 223, 0},
    {ACTOR_ACTION_READY_DODGE_FORWARD, 224, 0},
    {ACTOR_ACTION_READY_DODGE_BACKWARD, 225, 0},
    {ACTOR_ACTION_READY_DODGE_RIGHT, 226, 0},
    {ACTOR_ACTION_READY_DODGE_LEFT, 227, 0},
    {ACTOR_ACTION_JUMP_NEUTRAL, 228, 0},
    {ACTOR_ACTION_LAND, 229, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 230, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 983, 0},
    {ACTOR_ACTION_TAUNT, 231, 0},
    {ACTOR_ACTION_ATTACK_START, 232, 0},
    {ACTOR_ACTION_ATTACK_COMBO_2, 233, 0},
    {ACTOR_ACTION_ATTACK_COMBO_3, 234, 0},
    {ACTOR_ACTION_ATTACK_COMBO_4, 235, 0},
    {ACTOR_ACTION_ATTACK_FORWARD, 236, 0},
    {ACTOR_ACTION_ATTACK_SPECIAL, 237, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 238, 0},
    {-1, -1, 0},
};

/* Negative registrations between catalog-selected tables. No trial actor
 * definition points into these records; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_byakko_e4[2] = {
    {-1, -1, 0},
    {-1, -1, 0},
};
