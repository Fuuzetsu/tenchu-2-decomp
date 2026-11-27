#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Actor kinds: 0xef. */
MotionRegistry ActorMotions_yorojyu_ef[22] = {
    {ACTOR_ACTION_READY_IDLE, 311, 0},
    {ACTOR_ACTION_READY_FORWARD, 312, 0},
    {ACTOR_ACTION_READY_BACKWARD, 313, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 314, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 315, 0},
    {ACTOR_ACTION_READY_DODGE_FORWARD, 316, 0},
    {ACTOR_ACTION_READY_DODGE_BACKWARD, 317, 0},
    {ACTOR_ACTION_READY_DODGE_RIGHT, 318, 0},
    {ACTOR_ACTION_READY_DODGE_LEFT, 319, 0},
    {ACTOR_ACTION_JUMP_NEUTRAL, 320, 0},
    {ACTOR_ACTION_LAND, 321, 0},
    {ACTOR_ACTION_TAUNT, 1305, 0},
    {ACTOR_ACTION_ATTACK_START, 322, 0},
    {ACTOR_ACTION_ATTACK_COMBO_2, 323, 0},
    {ACTOR_ACTION_ATTACK_COMBO_3, 324, 0},
    {ACTOR_ACTION_ATTACK_COMBO_4, 325, 0},
    {ACTOR_ACTION_ATTACK_RIGHT, 326, 0},
    {ACTOR_ACTION_ATTACK_LEFT, 327, 0},
    {ACTOR_ACTION_ATTACK_FORWARD, 328, 0},
    {ACTOR_ACTION_ATTACK_SPECIAL, 329, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 330, 0},
    {-1, -1, 0},
};

/* Actor kinds: 0xf0. */
MotionRegistry ActorMotions_toda_f0[20] = {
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

/* Separate negative registrations following the main module tables. No
 * actor-catalog pointer selects them; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_yorojyu_toda[1] = {
    {-1, -1, 0},
};
