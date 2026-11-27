#include "actor_registry.h"

/* Action, clip identifier and resolved clip cache, including the terminator. */

/* Trial actor kinds: 0xf6. */
MotionRegistry ActorMotions_suzaku_f6[26] = {
    {0x0000, 926, 0},
    {0x0003, 927, 0},
    {0x0001, 928, 0},
    {0x0002, 929, 0},
    {0x0100, 930, 0},
    {0x0103, 931, 0},
    {0x0104, 932, 0},
    {0x0101, 933, 0},
    {0x0102, 934, 0},
    {0x0111, 935, 0},
    {0x0112, 936, 0},
    {0x0113, 937, 0},
    {0x0114, 938, 0},
    {0x0600, 939, 0},
    {ACTOR_ACTION_LAND, 940, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 941, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 984, 0},
    {ACTOR_ACTION_TAUNT, 942, 0},
    {0x0900, 943, 0},
    {0x0901, 944, 0},
    {0x0904, 945, 0},
    {0x0905, 946, 0},
    {0x0910, 947, 0},
    {0x0915, 948, 0},
    {0x0916, 949, 0},
    {-1, -1, 0},
};

/* Negative registrations between catalog-selected tables. No trial actor
 * definition points into these records; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_suzaku_f6[2] = {
    {-1, -1, 0},
    {-1, -1, 0},
};
