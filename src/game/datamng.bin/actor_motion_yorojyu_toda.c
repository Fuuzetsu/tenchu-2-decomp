#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Actor kinds: 0xef. */
MotionRegistry ActorMotions_yorojyu_ef[22] = {
    {0x0100, 311, 0},
    {0x0103, 312, 0},
    {0x0104, 313, 0},
    {0x0101, 314, 0},
    {0x0102, 315, 0},
    {0x0111, 316, 0},
    {0x0112, 317, 0},
    {0x0113, 318, 0},
    {0x0114, 319, 0},
    {0x0600, 320, 0},
    {ACTOR_ACTION_LAND, 321, 0},
    {ACTOR_ACTION_TAUNT, 1305, 0},
    {0x0900, 322, 0},
    {0x0901, 323, 0},
    {0x0904, 324, 0},
    {0x0905, 325, 0},
    {0x0907, 326, 0},
    {0x090a, 327, 0},
    {0x0910, 328, 0},
    {0x0915, 329, 0},
    {0x0916, 330, 0},
    {-1, -1, 0},
};

/* Actor kinds: 0xf0. */
MotionRegistry ActorMotions_toda_f0[20] = {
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
