#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Actor kinds: 0xf1. */
MotionRegistry ActorMotions_motohide_f1[17] = {
    {ACTOR_ACTION_READY_IDLE, 1146, 0},
    {ACTOR_ACTION_READY_FORWARD, 1147, 0},
    {ACTOR_ACTION_READY_BACKWARD, 1148, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 1149, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 1150, 0},
    {ACTOR_ACTION_READY_DODGE_FORWARD, 1267, 0},
    {ACTOR_ACTION_READY_DODGE_BACKWARD, 1265, 0},
    {ACTOR_ACTION_READY_DODGE_RIGHT, 1268, 0},
    {ACTOR_ACTION_READY_DODGE_LEFT, 1266, 0},
    {ACTOR_ACTION_TAUNT, 1269, 0},
    {ACTOR_ACTION_ATTACK_START, 1263, 0},
    {ACTOR_ACTION_ATTACK_COMBO_2, 1264, 0},
    {ACTOR_ACTION_ATTACK_RIGHT, 1279, 0},
    {ACTOR_ACTION_ATTACK_LEFT, 1280, 0},
    {ACTOR_ACTION_ATTACK_SPECIAL, ACTOR_CLIP_MOTOHIDE_ATTACK_SPECIAL, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 1151, 0},
    {-1, -1, 0},
};

/* Separate negative registrations following the main module tables. No
 * actor-catalog pointer selects them; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_motohide[1] = {
    {-1, -1, 0},
};
