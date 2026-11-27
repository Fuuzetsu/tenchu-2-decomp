#include "actor_registry.h"

/* No trial actor-catalog pointer selects this copy. The complete registration
 * is identical to the isi, mati_o and mura1 civilian tables; it does not
 * establish which actor, if any, was intended to select this separate copy. */
MotionRegistry UnassignedCivilianMotions[15] = {
    {0x0000, 701, 0},
    {0x0003, 702, 0},
    {0x0001, 703, 0},
    {0x0002, 704, 0},
    {0x0100, 705, 0},
    {0x0103, 706, 0},
    {0x0104, 707, 0},
    {0x0101, 708, 0},
    {0x0102, 709, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 710, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 711, 0},
    {ACTOR_ACTION_IDLE_GESTURE, 712, 0},
    {0x0708, 713, 0},
    {ACTOR_ACTION_COMBAT_ALERT, 714, 0},
    {-1, -1, 0},
};
