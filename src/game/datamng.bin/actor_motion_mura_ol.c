#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Main-game actor kinds: 0x66. */
MotionRegistry ActorMotions_mura1_66[15] = {
    {ACTOR_ACTION_NORMAL_IDLE, 701, 0},
    {ACTOR_ACTION_NORMAL_FORWARD, 702, 0},
    {ACTOR_ACTION_NORMAL_TURN_RIGHT, 703, 0},
    {ACTOR_ACTION_NORMAL_TURN_LEFT, 704, 0},
    {ACTOR_ACTION_READY_IDLE, 705, 0},
    {ACTOR_ACTION_READY_FORWARD, 706, 0},
    {ACTOR_ACTION_READY_BACKWARD, 707, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 708, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 709, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 710, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 711, 0},
    {ACTOR_ACTION_IDLE_GESTURE, 712, 0},
    {0x0708, 713, 0},
    {ACTOR_ACTION_COMBAT_ALERT, 714, 0},
    {-1, -1, 0},
};

/* Main-game actor kinds: 0x67, 0x6b. */
MotionRegistry ActorMotions_ol_67[16] = {
    {ACTOR_ACTION_NORMAL_IDLE, 715, 0},
    {ACTOR_ACTION_NORMAL_FORWARD, 716, 0},
    {ACTOR_ACTION_NORMAL_TURN_RIGHT, 717, 0},
    {ACTOR_ACTION_NORMAL_TURN_LEFT, 1273, 0},
    {ACTOR_ACTION_READY_IDLE, 718, 0},
    {ACTOR_ACTION_READY_FORWARD, 721, 0},
    {ACTOR_ACTION_READY_BACKWARD, 722, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 1282, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 1283, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 719, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 720, 0},
    {ACTOR_ACTION_IDLE_GESTURE, 723, 0},
    {0x0708, 724, 0},
    {ACTOR_ACTION_HURT_FRONT, 1070, 0},
    {ACTOR_ACTION_DEATH_NORMAL, 725, 0},
    {-1, -1, 0},
};
