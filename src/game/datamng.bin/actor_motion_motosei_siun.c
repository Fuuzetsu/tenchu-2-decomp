#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Actor kinds: 0xe7. */
MotionRegistry ActorMotions_motosei_e7[18] = {
    {ACTOR_ACTION_READY_IDLE, 239, 0},
    {ACTOR_ACTION_READY_FORWARD, 240, 0},
    {ACTOR_ACTION_READY_BACKWARD, 241, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 242, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 243, 0},
    {0x0111, 244, 0},
    {0x0112, 245, 0},
    {0x0113, 246, 0},
    {0x0114, 247, 0},
    {ACTOR_ACTION_JUMP_NEUTRAL, 248, 0},
    {ACTOR_ACTION_LAND, 249, 0},
    {ACTOR_ACTION_TAUNT, 250, 0},
    {ACTOR_ACTION_ATTACK_START, 251, 0},
    {ACTOR_ACTION_ATTACK_COMBO_2, 252, 0},
    {ACTOR_ACTION_ATTACK_RIGHT, 253, 0},
    {ACTOR_ACTION_ATTACK_LEFT, 1281, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 255, 0},
    {-1, -1, 0},
};

/* Actor kinds: 0xed. */
MotionRegistry ActorMotions_siun_ed[19] = {
    {ACTOR_ACTION_READY_IDLE, 256, 0},
    {ACTOR_ACTION_READY_FORWARD, 257, 0},
    {ACTOR_ACTION_READY_BACKWARD, 258, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 259, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 260, 0},
    {0x0111, 261, 0},
    {0x0112, 262, 0},
    {0x0113, 263, 0},
    {0x0114, 264, 0},
    {ACTOR_ACTION_JUMP_NEUTRAL, 265, 0},
    {ACTOR_ACTION_LAND, 266, 0},
    {ACTOR_ACTION_TAUNT, 267, 0},
    {ACTOR_ACTION_ATTACK_START, 268, 0},
    {ACTOR_ACTION_ATTACK_RIGHT, 269, 0},
    {ACTOR_ACTION_ATTACK_LEFT, 270, 0},
    {ACTOR_ACTION_ATTACK_FORWARD, 271, 0},
    {ACTOR_ACTION_ATTACK_SPECIAL, 272, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 273, 0},
    {-1, -1, 0},
};

/* Separate negative registrations following the main module tables. No
 * actor-catalog pointer selects them; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_motosei_siun[1] = {
    {-1, -1, 0},
};
