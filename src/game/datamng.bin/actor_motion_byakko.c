#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Actor kinds: 0xe4. */
MotionRegistry ActorMotions_byakko_e4[20] = {
    {ACTOR_ACTION_READY_IDLE, 219, 0},
    {ACTOR_ACTION_READY_FORWARD, 220, 0},
    {ACTOR_ACTION_READY_BACKWARD, 221, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 222, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 223, 0},
    {0x0111, 224, 0},
    {0x0112, 225, 0},
    {0x0113, 226, 0},
    {0x0114, 227, 0},
    {0x0600, 228, 0},
    {ACTOR_ACTION_LAND, 229, 0},
    {ACTOR_ACTION_TAUNT, 231, 0},
    {0x0900, 232, 0},
    {0x0901, 233, 0},
    {0x0904, 234, 0},
    {0x0905, 235, 0},
    {0x0910, 236, 0},
    {0x0915, 237, 0},
    {0x0916, 238, 0},
    {-1, -1, 0},
};
