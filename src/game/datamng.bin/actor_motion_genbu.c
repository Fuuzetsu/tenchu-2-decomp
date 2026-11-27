#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Actor kinds: 0xe6. */
MotionRegistry ActorMotions_genbu_e6[18] = {
    {ACTOR_ACTION_READY_IDLE, 196, 0},
    {ACTOR_ACTION_READY_FORWARD, 197, 0},
    {ACTOR_ACTION_READY_BACKWARD, 198, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 199, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 200, 0},
    {0x0111, 201, 0},
    {0x0112, 202, 0},
    {0x0113, 203, 0},
    {0x0114, 204, 0},
    {0x0600, 205, 0},
    {ACTOR_ACTION_LAND, 821, 0},
    {ACTOR_ACTION_TAUNT, 207, 0},
    {0x0900, 208, 0},
    {0x0901, 209, 0},
    {0x0907, 211, 0},
    {0x090a, 212, 0},
    {0x0916, 214, 0},
    {-1, -1, 0},
};

/* Actor kinds: 0xfa. */
MotionRegistry ActorMotions_genbu_fa[20] = {
    {ACTOR_ACTION_READY_IDLE, 196, 0},
    {ACTOR_ACTION_READY_FORWARD, 197, 0},
    {ACTOR_ACTION_READY_BACKWARD, 198, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 199, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 200, 0},
    {0x0111, 201, 0},
    {0x0112, 202, 0},
    {0x0113, 203, 0},
    {0x0114, 204, 0},
    {0x0600, 205, 0},
    {ACTOR_ACTION_LAND, 821, 0},
    {ACTOR_ACTION_TAUNT, 207, 0},
    {0x0900, 208, 0},
    {0x0901, 209, 0},
    {0x0904, 210, 0},
    {0x0907, 211, 0},
    {0x090a, 212, 0},
    {0x0910, 213, 0},
    {0x0916, 214, 0},
    {-1, -1, 0},
};
