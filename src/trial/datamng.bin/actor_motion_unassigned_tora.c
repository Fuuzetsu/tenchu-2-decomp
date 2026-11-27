#include "actor_registry.h"

/* No entry in the trial actor catalog selects this table. It retains every
 * main-game Tora registration and adds four normal-state actions plus
 * draw/sheath actions; the action-to-clip association is the naming evidence. */
MotionRegistry UnassignedToraMotions[21] = {
    {ACTOR_ACTION_NORMAL_IDLE, 1050, 0},
    {ACTOR_ACTION_NORMAL_FORWARD, 1051, 0},
    {ACTOR_ACTION_NORMAL_TURN_RIGHT, 1052, 0},
    {ACTOR_ACTION_NORMAL_TURN_LEFT, 1053, 0},
    {ACTOR_ACTION_READY_IDLE, 1054, 0},
    {ACTOR_ACTION_READY_FORWARD, 1055, 0},
    {ACTOR_ACTION_READY_BACKWARD, 1056, 0},
    {ACTOR_ACTION_READY_TURN_RIGHT, 1057, 0},
    {ACTOR_ACTION_READY_TURN_LEFT, 1058, 0},
    {ACTOR_ACTION_READY_DODGE_FORWARD, 1304, 0},
    {ACTOR_ACTION_DRAW_WEAPON, 1059, 0},
    {ACTOR_ACTION_SHEATHE_WEAPON, 1060, 0},
    {ACTOR_ACTION_TAUNT, 1061, 0},
    {ACTOR_ACTION_ATTACK_START, 1062, 0},
    {ACTOR_ACTION_ATTACK_RIGHT, 1300, 0},
    {ACTOR_ACTION_ATTACK_LEFT, 1301, 0},
    {ACTOR_ACTION_ATTACK_FORWARD, 1302, 0},
    {ACTOR_ACTION_GUARD_RECOIL, 1063, 0},
    {ACTOR_ACTION_HURT_FRONT, 1064, 0},
    {ACTOR_ACTION_DEATH_NORMAL, 1065, 0},
    {-1, -1, 0},
};
