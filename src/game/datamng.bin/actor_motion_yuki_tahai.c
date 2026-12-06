#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Actor kinds: 0xe9. */
MotionRegistry ActorMotions_yuki_e9[20] = {
    {ACTOR_ACTION_READY_IDLE, 361, 0},
    {ACTOR_ACTION_READY_FORWARD, 362, 0},
    {ACTOR_ACTION_READY_BACKWARD, 363, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 364, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 364, 0},
    {ACTOR_ACTION_READY_DODGE_FORWARD, 365, 0},
    {ACTOR_ACTION_READY_DODGE_BACKWARD, 366, 0},
    {ACTOR_ACTION_READY_DODGE_RIGHT, 367, 0},
    {ACTOR_ACTION_READY_DODGE_LEFT, 368, 0},
    {ACTOR_ACTION_JUMP_NEUTRAL, 369, 0},
    {ACTOR_ACTION_LAND, 370, 0},
    {ACTOR_ACTION_TAUNT, 371, 0},
    {ACTOR_ACTION_ATTACK_START, 372, 0},
    {ACTOR_ACTION_ATTACK_COMBO_2, 373, 0},
    {ACTOR_ACTION_ATTACK_RIGHT, ACTOR_CLIP_YUKI_ATTACK_RIGHT, 0},
    {ACTOR_ACTION_ATTACK_LEFT, ACTOR_CLIP_YUKI_ATTACK_LEFT, 0},
    {ACTOR_ACTION_ATTACK_SPECIAL, ACTOR_CLIP_YUKI_ATTACK_SPECIAL, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 376, 0},
    {ACTOR_ACTION_HURT_FRONT, 1069, 0},
    {-1, -1, 0},
};

/* Actor kinds: 0xe2. */
MotionRegistry ActorMotions_tahai_e2[21] = {
    {ACTOR_ACTION_READY_IDLE, 992, 0},
    {ACTOR_ACTION_READY_FORWARD, 993, 0},
    {ACTOR_ACTION_READY_BACKWARD, 994, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 995, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 996, 0},
    {ACTOR_ACTION_READY_DODGE_FORWARD, 997, 0},
    {ACTOR_ACTION_READY_DODGE_BACKWARD, 998, 0},
    {ACTOR_ACTION_READY_DODGE_RIGHT, 999, 0},
    {ACTOR_ACTION_READY_DODGE_LEFT, 1000, 0},
    {ACTOR_ACTION_JUMP_NEUTRAL, 1027, 0},
    {ACTOR_ACTION_LAND, 1001, 0},
    {ACTOR_ACTION_TAUNT, 1003, 0},
    {ACTOR_ACTION_ATTACK_START, 377, 0},
    {ACTOR_ACTION_ATTACK_COMBO_2, 378, 0},
    {ACTOR_ACTION_ATTACK_COMBO_3, 379, 0},
    {ACTOR_ACTION_ATTACK_RIGHT, 1029, 0},
    {ACTOR_ACTION_ATTACK_LEFT, 1030, 0},
    {ACTOR_ACTION_ATTACK_FORWARD, 380, 0},
    {ACTOR_ACTION_ATTACK_SPECIAL, 381, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 1004, 0},
    {-1, -1, 0},
};

/* Separate negative registrations following the main module tables. No
 * actor-catalog pointer selects them; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_yuki_tahai[1] = {
    {-1, -1, 0},
};
