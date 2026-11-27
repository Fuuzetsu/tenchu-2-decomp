#include "actor_registry.h"

/* Action, clip identifier and resolved clip cache, including the terminator. */

/* Trial actor kinds: 0xed. */
MotionRegistry ActorMotions_siun_ed[25] = {
    {0x0000, 823, 0},
    {0x0003, 824, 0},
    {0x0001, 825, 0},
    {0x0002, 826, 0},
    {0x0100, 256, 0},
    {0x0103, 257, 0},
    {0x0104, 258, 0},
    {0x0101, 259, 0},
    {0x0102, 260, 0},
    {0x0111, 261, 0},
    {0x0112, 262, 0},
    {0x0113, 263, 0},
    {0x0114, 264, 0},
    {0x0600, 265, 0},
    {ACTOR_ACTION_LAND, 266, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 827, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 828, 0},
    {ACTOR_ACTION_TAUNT, 267, 0},
    {0x0900, 268, 0},
    {0x0907, 269, 0},
    {0x090a, 270, 0},
    {0x0910, 271, 0},
    {0x0915, 272, 0},
    {0x0916, 273, 0},
    {-1, -1, 0},
};

/* Negative registrations between catalog-selected tables. No trial actor
 * definition points into these records; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_siun_ed[1] = {
    {-1, -1, 0},
};
