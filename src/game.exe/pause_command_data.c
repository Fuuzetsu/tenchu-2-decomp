#include "mission.h"

/* Newest input first, including releases. RunMission compares full signed
 * halfwords and shifts its history only when the polled input changes. */
short PauseHealingCommand[PAUSE_HEALING_COMMAND_COUNT] = {
    0, PAD_ATTACK, PAD_ATTACK | PAD_UP, PAD_ATTACK,
    PAD_ATTACK | PAD_LEFT, PAD_ATTACK, PAD_ATTACK | PAD_DOWN, PAD_ATTACK,
    PAD_ATTACK | PAD_RIGHT, PAD_ATTACK, PAD_ATTACK | PAD_NEXT_ITEM
};

short PausePowerCommand[PAUSE_POWER_COMMAND_COUNT] = {
    0, PAD_USE_ITEM, PAD_USE_ITEM | PAD_UP, PAD_USE_ITEM,
    PAD_USE_ITEM | PAD_DOWN, PAD_USE_ITEM, PAD_USE_ITEM | PAD_RIGHT, PAD_USE_ITEM,
    PAD_USE_ITEM | PAD_LEFT, PAD_USE_ITEM, 0, PAD_PREVIOUS_ITEM,
    0, PAD_PREVIOUS_ITEM, 0, PAD_NEXT_ITEM, 0, PAD_NEXT_ITEM,
    0, PAD_CROUCH, 0, PAD_CROUCH, 0, PAD_LOOK, 0, PAD_LOOK
};
