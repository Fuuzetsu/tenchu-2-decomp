#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Actor kinds: 0xf7. */
MotionRegistry ActorMotions_suza_m_f7[17] = {
    {ACTOR_ACTION_READY_IDLE, 930, 0},
    {ACTOR_ACTION_READY_FORWARD, 931, 0},
    {ACTOR_ACTION_READY_BACKWARD, 932, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 933, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 934, 0},
    {ACTOR_ACTION_READY_DODGE_FORWARD, 935, 0},
    {ACTOR_ACTION_READY_DODGE_BACKWARD, 936, 0},
    {ACTOR_ACTION_READY_DODGE_RIGHT, 937, 0},
    {ACTOR_ACTION_READY_DODGE_LEFT, 938, 0},
    {ACTOR_ACTION_JUMP_NEUTRAL, 939, 0},
    {ACTOR_ACTION_LAND, 940, 0},
    {ACTOR_ACTION_TAUNT, 942, 0},
    {ACTOR_ACTION_ATTACK_START, 943, 0},
    {ACTOR_ACTION_ATTACK_COMBO_2, 944, 0},
    {ACTOR_ACTION_ATTACK_FORWARD, 947, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 949, 0},
    {-1, -1, 0},
};

/* Actor kinds: 0xf6. */
MotionRegistry ActorMotions_suzaku_f6[20] = {
    {ACTOR_ACTION_READY_IDLE, 930, 0},
    {ACTOR_ACTION_READY_FORWARD, 931, 0},
    {ACTOR_ACTION_READY_BACKWARD, 932, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 933, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 934, 0},
    {ACTOR_ACTION_READY_DODGE_FORWARD, 935, 0},
    {ACTOR_ACTION_READY_DODGE_BACKWARD, 936, 0},
    {ACTOR_ACTION_READY_DODGE_RIGHT, 937, 0},
    {ACTOR_ACTION_READY_DODGE_LEFT, 938, 0},
    {ACTOR_ACTION_JUMP_NEUTRAL, 939, 0},
    {ACTOR_ACTION_LAND, 940, 0},
    {ACTOR_ACTION_TAUNT, 942, 0},
    {ACTOR_ACTION_ATTACK_START, 943, 0},
    {ACTOR_ACTION_ATTACK_COMBO_2, 944, 0},
    {ACTOR_ACTION_ATTACK_COMBO_3, 945, 0},
    {ACTOR_ACTION_ATTACK_COMBO_4, 946, 0},
    {ACTOR_ACTION_ATTACK_FORWARD, 947, 0},
    {ACTOR_ACTION_ATTACK_SPECIAL, 948, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 949, 0},
    {-1, -1, 0},
};

/* Separate negative registrations following the main module tables. No
 * actor-catalog pointer selects them; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_suzaku[1] = {
    {-1, -1, 0},
};
