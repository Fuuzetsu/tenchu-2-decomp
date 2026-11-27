#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Actor kinds: 0xf1. */
MotionRegistry ActorMotions_motohide_f1[17] = {
    {0x0100, 1146, 0},
    {0x0103, 1147, 0},
    {0x0104, 1148, 0},
    {0x0101, 1149, 0},
    {0x0102, 1150, 0},
    {0x0111, 1267, 0},
    {0x0112, 1265, 0},
    {0x0113, 1268, 0},
    {0x0114, 1266, 0},
    {ACTOR_ACTION_TAUNT, 1269, 0},
    {0x0900, 1263, 0},
    {0x0901, 1264, 0},
    {0x0907, 1279, 0},
    {0x090a, 1280, 0},
    {0x0915, 1167, 0},
    {0x0916, 1151, 0},
    {-1, -1, 0},
};
