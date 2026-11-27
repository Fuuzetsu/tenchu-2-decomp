#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Actor kinds: 0xe9. */
MotionRegistry ActorMotions_yuki_e9[20] = {
    {0x0100, 361, 0},
    {0x0103, 362, 0},
    {0x0104, 363, 0},
    {0x0101, 364, 0},
    {0x0102, 364, 0},
    {0x0111, 365, 0},
    {0x0112, 366, 0},
    {0x0113, 367, 0},
    {0x0114, 368, 0},
    {0x0600, 369, 0},
    {ACTOR_ACTION_LAND, 370, 0},
    {ACTOR_ACTION_TAUNT, 371, 0},
    {0x0900, 372, 0},
    {0x0901, 373, 0},
    {0x0907, 1296, 0},
    {0x090a, 374, 0},
    {0x0915, 375, 0},
    {0x0916, 376, 0},
    {0x0a00, 1069, 0},
    {-1, -1, 0},
};

/* Actor kinds: 0xe2. */
MotionRegistry ActorMotions_tahai_e2[21] = {
    {0x0100, 992, 0},
    {0x0103, 993, 0},
    {0x0104, 994, 0},
    {0x0101, 995, 0},
    {0x0102, 996, 0},
    {0x0111, 997, 0},
    {0x0112, 998, 0},
    {0x0113, 999, 0},
    {0x0114, 1000, 0},
    {0x0600, 1027, 0},
    {ACTOR_ACTION_LAND, 1001, 0},
    {ACTOR_ACTION_TAUNT, 1003, 0},
    {0x0900, 377, 0},
    {0x0901, 378, 0},
    {0x0904, 379, 0},
    {0x0907, 1029, 0},
    {0x090a, 1030, 0},
    {0x0910, 380, 0},
    {0x0915, 381, 0},
    {0x0916, 1004, 0},
    {-1, -1, 0},
};
