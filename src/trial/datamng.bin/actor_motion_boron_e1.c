#include "actor_registry.h"

/* Action, clip identifier and resolved clip cache, including the terminator. */

/* Trial actor kinds: 0xe1. */
MotionRegistry ActorMotions_boron_e1[24] = {
    {0x0000, 296, 0},
    {0x0003, 899, 0},
    {0x0001, 297, 0},
    {0x0002, 298, 0},
    {0x0100, 299, 0},
    {0x0103, 300, 0},
    {0x0104, 900, 0},
    {0x0101, 901, 0},
    {0x0102, 902, 0},
    {0x0111, 301, 0},
    {0x0112, 903, 0},
    {0x0113, 302, 0},
    {0x0114, 303, 0},
    {0x0600, 304, 0},
    {ACTOR_ACTION_LAND, 305, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 306, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 985, 0},
    {ACTOR_ACTION_TAUNT, 307, 0},
    {0x0900, 308, 0},
    {0x0901, 309, 0},
    {0x0904, 904, 0},
    {0x0915, 905, 0},
    {0x0916, 310, 0},
    {-1, -1, 0},
};

/* Negative registrations between catalog-selected tables. No trial actor
 * definition points into these records; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_boron_e1[1] = {
    {-1, -1, 0},
};
