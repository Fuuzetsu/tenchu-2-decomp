#include "actor_registry.h"

/* Action, clip identifier and resolved clip cache, including the terminator. */

/* Trial actor kinds: 0xe6. */
MotionRegistry ActorMotions_genbu_e6[26] = {
    {0x0000, 817, 0},
    {0x0003, 818, 0},
    {0x0001, 819, 0},
    {0x0002, 820, 0},
    {0x0100, 196, 0},
    {0x0103, 197, 0},
    {0x0104, 198, 0},
    {0x0101, 199, 0},
    {0x0102, 200, 0},
    {0x0111, 201, 0},
    {0x0112, 202, 0},
    {0x0113, 203, 0},
    {0x0114, 204, 0},
    {0x0600, 205, 0},
    {ACTOR_ACTION_LAND, 821, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 206, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 822, 0},
    {ACTOR_ACTION_TAUNT, 207, 0},
    {0x0900, 208, 0},
    {0x0901, 209, 0},
    {0x0904, 210, 0},
    {0x0907, 211, 0},
    {0x090a, 212, 0},
    {0x0910, 213, 0},
    {0x0916, 214, 0},
    {-1, -1, 0},
};

/* Negative registrations between catalog-selected tables. No trial actor
 * definition points into these records; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_genbu_e6[1] = {
    {-1, -1, 0},
};
