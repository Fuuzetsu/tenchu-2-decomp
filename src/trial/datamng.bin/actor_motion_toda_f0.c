#include "actor_registry.h"

/* Action, clip identifier and resolved clip cache, including the terminator. */

/* Trial actor kinds: 0xf0. */
MotionRegistry ActorMotions_toda_f0[26] = {
    {0x0000, 950, 0},
    {0x0003, 951, 0},
    {0x0001, 952, 0},
    {0x0002, 953, 0},
    {0x0100, 906, 0},
    {0x0103, 907, 0},
    {0x0104, 908, 0},
    {0x0101, 954, 0},
    {0x0102, 955, 0},
    {0x0111, 956, 0},
    {0x0112, 957, 0},
    {0x0113, 958, 0},
    {0x0114, 959, 0},
    {0x0600, 909, 0},
    {ACTOR_ACTION_LAND, 960, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 331, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 986, 0},
    {ACTOR_ACTION_TAUNT, 332, 0},
    {0x0900, 333, 0},
    {0x0901, 334, 0},
    {0x0904, 961, 0},
    {0x0907, 335, 0},
    {0x090a, 336, 0},
    {0x0910, 337, 0},
    {0x0916, 338, 0},
    {-1, -1, 0},
};

/* Negative registrations between catalog-selected tables. No trial actor
 * definition points into these records; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_toda_f0[1] = {
    {-1, -1, 0},
};
