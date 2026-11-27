#include "actor_registry.h"

/* Action, clip identifier and resolved clip cache, including the terminator. */

/* Trial actor kinds: 0xe8. */
MotionRegistry ActorMotions_kamadoma_e8[25] = {
    {ACTOR_ACTION_NORMAL_IDLE, 339, 0},
    {ACTOR_ACTION_NORMAL_FORWARD, 340, 0},
    {ACTOR_ACTION_NORMAL_TURN_RIGHT, 341, 0},
    {ACTOR_ACTION_NORMAL_TURN_LEFT, 342, 0},
    {ACTOR_ACTION_READY_IDLE, 343, 0},
    {ACTOR_ACTION_READY_FORWARD, 344, 0},
    {ACTOR_ACTION_READY_BACKWARD, 345, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 346, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 347, 0},
    {ACTOR_ACTION_READY_DODGE_FORWARD, 348, 0},
    {ACTOR_ACTION_READY_DODGE_BACKWARD, 349, 0},
    {ACTOR_ACTION_READY_DODGE_RIGHT, 350, 0},
    {ACTOR_ACTION_READY_DODGE_LEFT, 351, 0},
    {ACTOR_ACTION_JUMP_NEUTRAL, 352, 0},
    {ACTOR_ACTION_LAND, 353, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 354, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 987, 0},
    {ACTOR_ACTION_TAUNT, 1286, 0},
    {ACTOR_ACTION_ATTACK_START, 355, 0},
    {ACTOR_ACTION_ATTACK_COMBO_2, 356, 0},
    {ACTOR_ACTION_ATTACK_COMBO_3, 357, 0},
    {ACTOR_ACTION_ATTACK_RIGHT, 358, 0},
    {ACTOR_ACTION_ATTACK_FORWARD, 359, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 360, 0},
    {-1, -1, 0},
};

/* Negative registrations between catalog-selected tables. No trial actor
 * definition points into these records; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_kamadoma_e8[2] = {
    {-1, -1, 0},
    {-1, -1, 0},
};
