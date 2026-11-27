#include "actor_registry.h"

/* Neither main nor trial actor catalogs select their copy of this table.
 * The complete registration is identical to the isi, mati_o and mura1 civilian
 * tables; it does not
 * establish which actor, if any, was intended to select this separate copy. */
MotionRegistry UnassignedCivilianMotions[15] = {
    {ACTOR_ACTION_NORMAL_IDLE, 701, 0},
    {ACTOR_ACTION_NORMAL_FORWARD, 702, 0},
    {ACTOR_ACTION_NORMAL_TURN_RIGHT, 703, 0},
    {ACTOR_ACTION_NORMAL_TURN_LEFT, 704, 0},
    {ACTOR_ACTION_READY_IDLE, 705, 0},
    {ACTOR_ACTION_READY_FORWARD, 706, 0},
    {ACTOR_ACTION_READY_BACKWARD, 707, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 708, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 709, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 710, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 711, 0},
    {ACTOR_ACTION_IDLE_GESTURE, 712, 0},
    {ACTOR_ACTION_SUSPICIOUS_NOTICE, 713, 0},
    {ACTOR_ACTION_COMBAT_ALERT, 714, 0},
    {-1, -1, 0},
};
