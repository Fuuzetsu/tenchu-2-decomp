#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Actor kinds: 0xe6. */
MotionRegistry ActorMotions_genbu_e6[18] = {
    {ACTOR_ACTION_READY_IDLE, 196, 0},
    {ACTOR_ACTION_READY_FORWARD, 197, 0},
    {ACTOR_ACTION_READY_BACKWARD, 198, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 199, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 200, 0},
    {ACTOR_ACTION_READY_DODGE_FORWARD, 201, 0},
    {ACTOR_ACTION_READY_DODGE_BACKWARD, 202, 0},
    {ACTOR_ACTION_READY_DODGE_RIGHT, 203, 0},
    {ACTOR_ACTION_READY_DODGE_LEFT, 204, 0},
    {ACTOR_ACTION_JUMP_NEUTRAL, 205, 0},
    {ACTOR_ACTION_LAND, 821, 0},
    {ACTOR_ACTION_TAUNT, 207, 0},
    {ACTOR_ACTION_ATTACK_START, 208, 0},
    {ACTOR_ACTION_ATTACK_COMBO_2, 209, 0},
    {ACTOR_ACTION_ATTACK_RIGHT, 211, 0},
    {ACTOR_ACTION_ATTACK_LEFT, 212, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 214, 0},
    {-1, -1, 0},
};

/* Actor kinds: 0xfa. */
MotionRegistry ActorMotions_genbu_fa[20] = {
    {ACTOR_ACTION_READY_IDLE, 196, 0},
    {ACTOR_ACTION_READY_FORWARD, 197, 0},
    {ACTOR_ACTION_READY_BACKWARD, 198, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 199, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 200, 0},
    {ACTOR_ACTION_READY_DODGE_FORWARD, 201, 0},
    {ACTOR_ACTION_READY_DODGE_BACKWARD, 202, 0},
    {ACTOR_ACTION_READY_DODGE_RIGHT, 203, 0},
    {ACTOR_ACTION_READY_DODGE_LEFT, 204, 0},
    {ACTOR_ACTION_JUMP_NEUTRAL, 205, 0},
    {ACTOR_ACTION_LAND, 821, 0},
    {ACTOR_ACTION_TAUNT, 207, 0},
    {ACTOR_ACTION_ATTACK_START, 208, 0},
    {ACTOR_ACTION_ATTACK_COMBO_2, 209, 0},
    {ACTOR_ACTION_ATTACK_COMBO_3, 210, 0},
    {ACTOR_ACTION_ATTACK_RIGHT, 211, 0},
    {ACTOR_ACTION_ATTACK_LEFT, 212, 0},
    {ACTOR_ACTION_ATTACK_FORWARD, 213, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 214, 0},
    {-1, -1, 0},
};

/* Separate negative registrations following the main module tables. No
 * actor-catalog pointer selects them; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_genbu[1] = {
    {-1, -1, 0},
};
