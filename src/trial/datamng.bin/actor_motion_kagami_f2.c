#include "actor_registry.h"

/* Action, clip identifier and resolved clip cache, including the terminator. */

/* Trial actor kinds: 0xf2. */
MotionRegistry ActorMotions_kagami_f2[27] = {
    {0x0000, 1120, 0},
    {0x0003, 1121, 0},
    {0x0001, 1122, 0},
    {0x0002, 1123, 0},
    {0x0100, 1124, 0},
    {0x0103, 1125, 0},
    {0x0104, 1126, 0},
    {0x0101, 1127, 0},
    {0x0102, 1128, 0},
    {0x0111, 1129, 0},
    {0x0112, 1130, 0},
    {0x0113, 1131, 0},
    {0x0114, 1132, 0},
    {0x0600, 1133, 0},
    {ACTOR_ACTION_LAND, 1134, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 1135, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 1136, 0},
    {ACTOR_ACTION_TAUNT, 1137, 0},
    {0x0900, 1138, 0},
    {0x0901, 1139, 0},
    {0x0904, 1140, 0},
    {0x0907, 1141, 0},
    {0x090a, 1142, 0},
    {0x0910, 1143, 0},
    {0x0915, 1144, 0},
    {0x0916, 1166, 0},
    {-1, -1, 0},
};

/* Negative registrations between catalog-selected tables. No trial actor
 * definition points into these records; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_kagami_f2[2] = {
    {-1, -1, 0},
    {-1, -1, 0},
};
