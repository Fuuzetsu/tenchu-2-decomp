#include "actor_registry.h"

/* Action, clip identifier and resolved clip cache, including the terminator. */

/* Trial actor kinds: 0xe0. */
MotionRegistry ActorMotions_garan_e0[25] = {
    {0x0000, 274, 0},
    {0x0003, 275, 0},
    {0x0001, 276, 0},
    {0x0002, 1323, 0},
    {0x0100, 277, 0},
    {0x0103, 278, 0},
    {0x0104, 279, 0},
    {0x0101, 280, 0},
    {0x0102, 280, 0},
    {0x0111, 281, 0},
    {0x0112, 282, 0},
    {0x0113, 283, 0},
    {0x0114, 284, 0},
    {0x0600, 285, 0},
    {ACTOR_ACTION_LAND, 286, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 287, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 288, 0},
    {ACTOR_ACTION_TAUNT, 289, 0},
    {0x0900, 290, 0},
    {0x0907, 291, 0},
    {0x090a, 292, 0},
    {0x0910, 293, 0},
    {0x0915, 294, 0},
    {0x0916, 295, 0},
    {-1, -1, 0},
};

/* Negative registrations between catalog-selected tables. No trial actor
 * definition points into these records; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_garan_e0[1] = {
    {-1, -1, 0},
};
