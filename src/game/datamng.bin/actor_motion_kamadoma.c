#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Actor kinds: 0xe8. */
MotionRegistry ActorMotions_kamadoma_e8[20] = {
    {0x0100, 343, 0},
    {0x0103, 344, 0},
    {0x0104, 345, 0},
    {0x0101, 346, 0},
    {0x0102, 347, 0},
    {0x0111, 348, 0},
    {0x0112, 349, 0},
    {0x0113, 350, 0},
    {0x0114, 351, 0},
    {0x0600, 352, 0},
    {ACTOR_ACTION_LAND, 353, 0},
    {ACTOR_ACTION_TAUNT, 1286, 0},
    {0x0900, 355, 0},
    {0x0901, 356, 0},
    {0x0904, 357, 0},
    {0x0907, 358, 0},
    {0x090a, 358, 0},
    {0x0910, 359, 0},
    {0x0916, 360, 0},
    {-1, -1, 0},
};
