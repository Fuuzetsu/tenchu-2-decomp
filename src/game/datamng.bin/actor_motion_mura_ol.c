#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Main-game actor kinds: 0x66. */
MotionRegistry ActorMotions_mura1_66[15] = {
    {0x0000, 701, 0},
    {0x0003, 702, 0},
    {0x0001, 703, 0},
    {0x0002, 704, 0},
    {0x0100, 705, 0},
    {0x0103, 706, 0},
    {0x0104, 707, 0},
    {0x0101, 708, 0},
    {0x0102, 709, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 710, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 711, 0},
    {ACTOR_ACTION_IDLE_GESTURE, 712, 0},
    {0x0708, 713, 0},
    {ACTOR_ACTION_COMBAT_ALERT, 714, 0},
    {-1, -1, 0},
};

/* Main-game actor kinds: 0x67, 0x6b. */
MotionRegistry ActorMotions_ol_67[16] = {
    {0x0000, 715, 0},
    {0x0003, 716, 0},
    {0x0001, 717, 0},
    {0x0002, 1273, 0},
    {0x0100, 718, 0},
    {0x0103, 721, 0},
    {0x0104, 722, 0},
    {0x0101, 1282, 0},
    {0x0102, 1283, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 719, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 720, 0},
    {ACTOR_ACTION_IDLE_GESTURE, 723, 0},
    {0x0708, 724, 0},
    {0x0a00, 1070, 0},
    {0x0b00, 725, 0},
    {-1, -1, 0},
};
