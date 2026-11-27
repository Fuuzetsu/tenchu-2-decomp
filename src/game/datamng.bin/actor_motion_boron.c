#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Actor kinds: 0xe1. */
MotionRegistry ActorMotions_boron_e1[18] = {
    {0x0100, 299, 0},
    {0x0103, 300, 0},
    {0x0104, 900, 0},
    {0x0101, 901, 0},
    {0x0102, 902, 0},
    {0x0111, 301, 0},
    {0x0112, 903, 0},
    {0x0113, 302, 0},
    {0x0114, 303, 0},
    {0x0600, 304, 0},
    {ACTOR_ACTION_LAND, 305, 0},
    {ACTOR_ACTION_TAUNT, 307, 0},
    {0x0900, 308, 0},
    {0x0901, 309, 0},
    {0x0904, 904, 0},
    {0x0915, 905, 0},
    {0x0916, 310, 0},
    {-1, -1, 0},
};
