#include "actor_registry.h"

/* Action, clip identifier, resolved clip cache. The final negative action
 * ends each registration; model/motion loading fills only the cache field. */

/* Actor kinds: 0xf7. */
MotionRegistry ActorMotions_suza_m_f7[17] = {
    {0x0100, 930, 0},
    {0x0103, 931, 0},
    {0x0104, 932, 0},
    {0x0101, 933, 0},
    {0x0102, 934, 0},
    {0x0111, 935, 0},
    {0x0112, 936, 0},
    {0x0113, 937, 0},
    {0x0114, 938, 0},
    {0x0600, 939, 0},
    {ACTOR_ACTION_LAND, 940, 0},
    {ACTOR_ACTION_TAUNT, 942, 0},
    {0x0900, 943, 0},
    {0x0901, 944, 0},
    {0x0910, 947, 0},
    {0x0916, 949, 0},
    {-1, -1, 0},
};

/* Actor kinds: 0xf6. */
MotionRegistry ActorMotions_suzaku_f6[20] = {
    {0x0100, 930, 0},
    {0x0103, 931, 0},
    {0x0104, 932, 0},
    {0x0101, 933, 0},
    {0x0102, 934, 0},
    {0x0111, 935, 0},
    {0x0112, 936, 0},
    {0x0113, 937, 0},
    {0x0114, 938, 0},
    {0x0600, 939, 0},
    {ACTOR_ACTION_LAND, 940, 0},
    {ACTOR_ACTION_TAUNT, 942, 0},
    {0x0900, 943, 0},
    {0x0901, 944, 0},
    {0x0904, 945, 0},
    {0x0905, 946, 0},
    {0x0910, 947, 0},
    {0x0915, 948, 0},
    {0x0916, 949, 0},
    {-1, -1, 0},
};
