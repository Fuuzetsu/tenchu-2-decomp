#include "actor_registry.h"

/* Action, clip identifier and resolved clip cache, including the terminator. */

/* Trial actor kinds: 0xed. */
MotionRegistry ActorMotions_siun_ed[25] = {
    {ACTOR_ACTION_NORMAL_IDLE, 823, 0},
    {ACTOR_ACTION_NORMAL_FORWARD, 824, 0},
    {ACTOR_ACTION_NORMAL_TURN_RIGHT, 825, 0},
    {ACTOR_ACTION_NORMAL_TURN_LEFT, 826, 0},
    {ACTOR_ACTION_READY_IDLE, 256, 0},
    {ACTOR_ACTION_READY_FORWARD, 257, 0},
    {ACTOR_ACTION_READY_BACKWARD, 258, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 259, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 260, 0},
    {ACTOR_ACTION_READY_DODGE_FORWARD, 261, 0},
    {ACTOR_ACTION_READY_DODGE_BACKWARD, 262, 0},
    {ACTOR_ACTION_READY_DODGE_RIGHT, 263, 0},
    {ACTOR_ACTION_READY_DODGE_LEFT, 264, 0},
    {ACTOR_ACTION_JUMP_NEUTRAL, 265, 0},
    {ACTOR_ACTION_LAND, 266, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 827, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 828, 0},
    {ACTOR_ACTION_TAUNT, 267, 0},
    {ACTOR_ACTION_ATTACK_START, ACTOR_CLIP_SHIUNSAI_ATTACK_START, 0},
    {ACTOR_ACTION_ATTACK_RIGHT, ACTOR_CLIP_SHIUNSAI_ATTACK_RIGHT, 0},
    {ACTOR_ACTION_ATTACK_LEFT, ACTOR_CLIP_SHIUNSAI_ATTACK_LEFT, 0},
    {ACTOR_ACTION_ATTACK_FORWARD, ACTOR_CLIP_SHIUNSAI_ATTACK_FORWARD, 0},
    {ACTOR_ACTION_ATTACK_SPECIAL, ACTOR_CLIP_SHIUNSAI_ATTACK_SPECIAL, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 273, 0},
    {-1, -1, 0},
};

/* Negative registrations between catalog-selected tables. No trial actor
 * definition points into these records; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_siun_ed[1] = {
    {-1, -1, 0},
};
