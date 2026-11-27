#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Actor kinds: 0xe0. */
MotionRegistry ActorMotions_garan_e0[19] = {
    {0x0100, 277, 0},
    {0x0103, 278, 0},
    {0x0104, 279, 0},
    {0x0101, 280, 0},
    {0x0102, 280, 0},
    {0x0111, 281, 0},
    {0x0112, 282, 0},
    {0x0113, 283, 0},
    {0x0114, 284, 0},
    {0x0600, 285, 0},
    {ACTOR_ACTION_LAND, 286, 0},
    {ACTOR_ACTION_TAUNT, 289, 0},
    {0x0900, 290, 0},
    {0x0907, 291, 0},
    {0x090a, 292, 0},
    {0x0910, 293, 0},
    {0x0915, 294, 0},
    {0x0916, 295, 0},
    {-1, -1, 0},
};
