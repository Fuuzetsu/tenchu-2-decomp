#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Main-game actor kinds: 0xe3. */
MotionRegistry ActorMotions_syaohai_e3[22] = {
    {ACTOR_ACTION_READY_IDLE, 962, 0},
    {ACTOR_ACTION_READY_FORWARD, 963, 0},
    {ACTOR_ACTION_READY_BACKWARD, 964, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 965, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 966, 0},
    {0x0111, 967, 0},
    {0x0112, 968, 0},
    {0x0113, 969, 0},
    {0x0114, 970, 0},
    {0x0600, 971, 0},
    {ACTOR_ACTION_LAND, 972, 0},
    {ACTOR_ACTION_TAUNT, 973, 0},
    {0x0900, 974, 0},
    {0x0901, 975, 0},
    {0x0904, 976, 0},
    {0x0905, 977, 0},
    {0x0906, 978, 0},
    {0x0907, 979, 0},
    {0x090a, 980, 0},
    {0x0910, 981, 0},
    {0x0916, 982, 0},
    {-1, -1, 0},
};

/* Main-game actor kinds: 0xee. */
MotionRegistry ActorMotions_urano_ee[19] = {
    {ACTOR_ACTION_READY_IDLE, 383, 0},
    {ACTOR_ACTION_READY_FORWARD, 384, 0},
    {ACTOR_ACTION_READY_BACKWARD, 385, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 386, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 387, 0},
    {0x0111, 1321, 0},
    {0x0600, 388, 0},
    {ACTOR_ACTION_LAND, 389, 0},
    {ACTOR_ACTION_TAUNT, 391, 0},
    {0x0900, 392, 0},
    {0x0901, 393, 0},
    {0x0904, 394, 0},
    {0x0905, 395, 0},
    {0x0907, 396, 0},
    {0x090a, 396, 0},
    {0x0910, 1274, 0},
    {0x0915, 397, 0},
    {0x0916, 398, 0},
    {-1, -1, 0},
};

/* Main-game actor kinds: 0xea. */
MotionRegistry ActorMotions_namekuzi_ea[17] = {
    {ACTOR_ACTION_READY_IDLE, 399, 0},
    {ACTOR_ACTION_READY_FORWARD, 400, 0},
    {ACTOR_ACTION_READY_BACKWARD, 401, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 402, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 403, 0},
    {0x0111, 840, 0},
    {0x0112, 841, 0},
    {0x0113, 842, 0},
    {0x0114, 843, 0},
    {0x0600, 404, 0},
    {ACTOR_ACTION_LAND, 405, 0},
    {ACTOR_ACTION_TAUNT, 844, 0},
    {0x0900, 406, 0},
    {0x0901, 407, 0},
    {0x0915, 845, 0},
    {0x0916, 408, 0},
    {-1, -1, 0},
};

/* Main-game actor kinds: 0xeb. */
MotionRegistry ActorMotions_kutinawa_eb[17] = {
    {ACTOR_ACTION_READY_IDLE, 409, 0},
    {ACTOR_ACTION_READY_FORWARD, 410, 0},
    {ACTOR_ACTION_READY_BACKWARD, 411, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 412, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 1294, 0},
    {0x0111, 413, 0},
    {0x0112, 414, 0},
    {0x0113, 415, 0},
    {0x0114, 416, 0},
    {0x0600, 417, 0},
    {ACTOR_ACTION_LAND, 418, 0},
    {ACTOR_ACTION_TAUNT, 419, 0},
    {0x0900, 420, 0},
    {0x0901, 421, 0},
    {0x0910, 422, 0},
    {0x0916, 423, 0},
    {-1, -1, 0},
};

/* Main-game actor kinds: 0xec. */
MotionRegistry ActorMotions_kaeru_ec[17] = {
    {ACTOR_ACTION_READY_IDLE, 425, 0},
    {ACTOR_ACTION_READY_FORWARD, 426, 0},
    {ACTOR_ACTION_READY_BACKWARD, 427, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 428, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 1295, 0},
    {0x0111, 426, 0},
    {0x0112, 427, 0},
    {0x0113, 429, 0},
    {0x0114, 430, 0},
    {0x0600, 431, 0},
    {ACTOR_ACTION_LAND, 432, 0},
    {ACTOR_ACTION_TAUNT, 433, 0},
    {0x0900, 434, 0},
    {0x0901, 435, 0},
    {0x0910, 436, 0},
    {0x0916, 437, 0},
    {-1, -1, 0},
};

/* Main-game actor kinds: 0xe5. */
MotionRegistry ActorMotions_tora_e5[15] = {
    {ACTOR_ACTION_READY_IDLE, 1054, 0},
    {ACTOR_ACTION_READY_FORWARD, 1055, 0},
    {ACTOR_ACTION_READY_BACKWARD, 1056, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 1057, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 1058, 0},
    {0x0111, 1304, 0},
    {ACTOR_ACTION_TAUNT, 1061, 0},
    {0x0900, 1062, 0},
    {0x0907, 1300, 0},
    {0x090a, 1301, 0},
    {0x0910, 1302, 0},
    {0x0916, 1063, 0},
    {0x0a00, 1064, 0},
    {0x0b00, 1065, 0},
    {-1, -1, 0},
};
