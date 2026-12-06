#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Actor kinds: 0xe0. */
MotionRegistry ActorMotions_garan_e0[19] = {
    {ACTOR_ACTION_READY_IDLE, 277, 0},
    {ACTOR_ACTION_READY_FORWARD, 278, 0},
    {ACTOR_ACTION_READY_BACKWARD, 279, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 280, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 280, 0},
    {ACTOR_ACTION_READY_DODGE_FORWARD, 281, 0},
    {ACTOR_ACTION_READY_DODGE_BACKWARD, 282, 0},
    {ACTOR_ACTION_READY_DODGE_RIGHT, 283, 0},
    {ACTOR_ACTION_READY_DODGE_LEFT, 284, 0},
    {ACTOR_ACTION_JUMP_NEUTRAL, 285, 0},
    {ACTOR_ACTION_LAND, 286, 0},
    {ACTOR_ACTION_TAUNT, ACTOR_CLIP_GARAN_TAUNT, 0},
    {ACTOR_ACTION_ATTACK_START, 290, 0},
    {ACTOR_ACTION_ATTACK_RIGHT, 291, 0},
    {ACTOR_ACTION_ATTACK_LEFT, 292, 0},
    {ACTOR_ACTION_ATTACK_FORWARD, 293, 0},
    {ACTOR_ACTION_ATTACK_SPECIAL, 294, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 295, 0},
    {-1, -1, 0},
};

/* Separate negative registrations following the main module tables. No
 * actor-catalog pointer selects them; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_garan[1] = {
    {-1, -1, 0},
};
