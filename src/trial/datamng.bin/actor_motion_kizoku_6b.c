#include "actor_registry.h"

/* Action, clip identifier and resolved clip cache, including the terminator. */

/* Trial actor kinds: 0x6b. */
MotionRegistry ActorMotions_kizoku_6b[16] = {
    {ACTOR_ACTION_NORMAL_IDLE, 1306, 0},
    {ACTOR_ACTION_NORMAL_FORWARD, 1307, 0},
    {ACTOR_ACTION_NORMAL_TURN_RIGHT, 1308, 0},
    {ACTOR_ACTION_NORMAL_TURN_LEFT, 1309, 0},
    {ACTOR_ACTION_READY_IDLE, 1310, 0},
    {ACTOR_ACTION_READY_FORWARD, 1313, 0},
    {ACTOR_ACTION_READY_BACKWARD, 1314, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 1315, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 1316, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 1311, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 1312, 0},
    {ACTOR_ACTION_IDLE_GESTURE, 1317, 0},
    {0x0708, 1318, 0},
    {0x0a00, 1319, 0},
    {0x0b00, 1320, 0},
    {-1, -1, 0},
};
