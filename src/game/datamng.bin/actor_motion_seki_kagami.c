#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Actor kinds: 0x13. */
MotionRegistry ActorMotions_seki_13[1] = {
    {-1, -1, 0},
};

/* Actor kinds: 0xf5. */
MotionRegistry ActorMotions_kagami_f5[19] = {
    {ACTOR_ACTION_READY_IDLE, 1236, 0},
    {ACTOR_ACTION_READY_FORWARD, 1237, 0},
    {ACTOR_ACTION_READY_BACKWARD, 1238, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 1239, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 1240, 0},
    {ACTOR_ACTION_READY_DODGE_FORWARD, 1241, 0},
    {ACTOR_ACTION_READY_DODGE_BACKWARD, 1242, 0},
    {ACTOR_ACTION_READY_DODGE_RIGHT, 1243, 0},
    {ACTOR_ACTION_READY_DODGE_LEFT, 1244, 0},
    {ACTOR_ACTION_JUMP_NEUTRAL, 1245, 0},
    {ACTOR_ACTION_LAND, 1246, 0},
    {ACTOR_ACTION_TAUNT, 1247, 0},
    {ACTOR_ACTION_ATTACK_START, 1248, 0},
    {ACTOR_ACTION_ATTACK_COMBO_2, ACTOR_CLIP_KAGAMI_F5_ATTACK_COMBO_2, 0},
    {ACTOR_ACTION_ATTACK_RIGHT, ACTOR_CLIP_KAGAMI_F5_ATTACK_RIGHT, 0},
    {ACTOR_ACTION_ATTACK_LEFT, ACTOR_CLIP_KAGAMI_F5_ATTACK_LEFT, 0},
    {ACTOR_ACTION_ATTACK_FORWARD, ACTOR_CLIP_KAGAMI_F5_ATTACK_FORWARD, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 1253, 0},
    {-1, -1, 0},
};

/* Actor kinds: 0xf2. */
MotionRegistry ActorMotions_kagami_f2[21] = {
    {ACTOR_ACTION_READY_IDLE, 1124, 0},
    {ACTOR_ACTION_READY_FORWARD, 1125, 0},
    {ACTOR_ACTION_READY_BACKWARD, 1126, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 1127, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 1128, 0},
    {ACTOR_ACTION_READY_DODGE_FORWARD, 1129, 0},
    {ACTOR_ACTION_READY_DODGE_BACKWARD, 1130, 0},
    {ACTOR_ACTION_READY_DODGE_RIGHT, 1131, 0},
    {ACTOR_ACTION_READY_DODGE_LEFT, 1132, 0},
    {ACTOR_ACTION_JUMP_NEUTRAL, 1133, 0},
    {ACTOR_ACTION_LAND, 1134, 0},
    {ACTOR_ACTION_TAUNT, 1137, 0},
    {ACTOR_ACTION_ATTACK_START, 1138, 0},
    {ACTOR_ACTION_ATTACK_COMBO_2, 1139, 0},
    {ACTOR_ACTION_ATTACK_COMBO_3, 1140, 0},
    {ACTOR_ACTION_ATTACK_RIGHT, 1141, 0},
    {ACTOR_ACTION_ATTACK_LEFT, 1142, 0},
    {ACTOR_ACTION_ATTACK_FORWARD, 1143, 0},
    {ACTOR_ACTION_ATTACK_SPECIAL, 1144, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 1166, 0},
    {-1, -1, 0},
};

/* Separate negative registrations following the main module tables. No
 * actor-catalog pointer selects them; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_seki_kagami[1] = {
    {-1, -1, 0},
};
