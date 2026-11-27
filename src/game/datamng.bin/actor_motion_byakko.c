#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Actor kinds: 0xe4. */
MotionRegistry ActorMotions_byakko_e4[20] = {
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

/* Separate negative registrations following the main module tables. No
 * actor-catalog pointer selects them; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_byakko[1] = {
    {-1, -1, 0},
};
