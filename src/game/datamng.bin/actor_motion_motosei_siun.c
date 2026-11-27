#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Actor kinds: 0xe7. */
MotionRegistry ActorMotions_motosei_e7[18] = {
    {0x0100, 239, 0},
    {0x0103, 240, 0},
    {0x0104, 241, 0},
    {0x0101, 242, 0},
    {0x0102, 243, 0},
    {0x0111, 244, 0},
    {0x0112, 245, 0},
    {0x0113, 246, 0},
    {0x0114, 247, 0},
    {0x0600, 248, 0},
    {ACTOR_ACTION_LAND, 249, 0},
    {ACTOR_ACTION_TAUNT, 250, 0},
    {0x0900, 251, 0},
    {0x0901, 252, 0},
    {0x0907, 253, 0},
    {0x090a, 1281, 0},
    {0x0916, 255, 0},
    {-1, -1, 0},
};

/* Actor kinds: 0xed. */
MotionRegistry ActorMotions_siun_ed[19] = {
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
    {ACTOR_ACTION_TAUNT, 267, 0},
    {0x0900, 268, 0},
    {0x0907, 269, 0},
    {0x090a, 270, 0},
    {0x0910, 271, 0},
    {0x0915, 272, 0},
    {0x0916, 273, 0},
    {-1, -1, 0},
};
