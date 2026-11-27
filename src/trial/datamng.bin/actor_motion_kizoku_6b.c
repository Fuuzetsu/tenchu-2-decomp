#include "actor_registry.h"

/* Action, clip identifier and resolved clip cache, including the terminator. */

/* Trial actor kinds: 0x6b. */
MotionRegistry ActorMotions_kizoku_6b[16] = {
    {0x0000, 1306, 0},
    {0x0003, 1307, 0},
    {0x0001, 1308, 0},
    {0x0002, 1309, 0},
    {0x0100, 1310, 0},
    {0x0103, 1313, 0},
    {0x0104, 1314, 0},
    {0x0101, 1315, 0},
    {0x0102, 1316, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 1311, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 1312, 0},
    {ACTOR_ACTION_IDLE_GESTURE, 1317, 0},
    {0x0708, 1318, 0},
    {0x0a00, 1319, 0},
    {0x0b00, 1320, 0},
    {-1, -1, 0},
};
