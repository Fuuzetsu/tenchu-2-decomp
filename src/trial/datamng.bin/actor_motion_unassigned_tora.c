#include "actor_registry.h"

/* No entry in the trial actor catalog selects this table. It retains every
 * main-game Tora registration and adds four normal-state actions plus
 * draw/sheath actions; the action-to-clip association is the naming evidence. */
MotionRegistry UnassignedToraMotions[21] = {
    {0x0000, 1050, 0},
    {0x0003, 1051, 0},
    {0x0001, 1052, 0},
    {0x0002, 1053, 0},
    {0x0100, 1054, 0},
    {0x0103, 1055, 0},
    {0x0104, 1056, 0},
    {0x0101, 1057, 0},
    {0x0102, 1058, 0},
    {0x0111, 1304, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 1059, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 1060, 0},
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
