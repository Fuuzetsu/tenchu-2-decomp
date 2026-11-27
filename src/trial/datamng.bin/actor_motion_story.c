#include "actor_registry.h"

/* Trial story characters have explicit motion registrations.
 * Every table ends at its first negative action; caches start empty. */

/* Trial actor kinds: 0x10. */
MotionRegistry ActorMotions_matushin_10[7] = {
    {0x0000, 637, 0},
    {0x0003, 638, 0},
    {0x0001, 662, 0},
    {0x0002, 662, 0},
    {0x0100, 637, 0},
    {0x0708, 1350, 0},
    {-1, -1, 0},
};

/* Trial actor kinds: 0x11. */
MotionRegistry ActorMotions_kiku_11[6] = {
    {0x0000, 1107, 0},
    {0x0003, 1108, 0},
    {0x0001, 1109, 0},
    {0x0002, 1110, 0},
    {0x0100, 1111, 0},
    {-1, -1, 0},
};

/* Trial actor kinds: 0x12. */
MotionRegistry ActorMotions_kei_12[6] = {
    {0x0000, 1112, 0},
    {0x0003, 716, 0},
    {0x0001, 717, 0},
    {0x0002, 1273, 0},
    {0x0100, 1113, 0},
    {-1, -1, 0},
};

/* Trial actor kinds: 0x13. */
MotionRegistry ActorMotions_seki_13[2] = {
    {0x0000, 637, 0},
    {-1, -1, 0},
};

/* Negative registrations between catalog-selected tables. No trial actor
 * definition points into these records; their intended assignments are unknown. */
MotionRegistry ActorMotionTerminators_story[2] = {
    {-1, -1, 0},
    {-1, -1, 0},
};
