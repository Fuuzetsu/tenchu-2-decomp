#include "pad.h"

/* All five executables retain all four mappings, including menu/save/boot
 * copies whose recovered input paths select only the default mapping. */
#include "../shared/pad_button_default.inc"

PadButtonMap GamePadButtonMapping1[15] = {
    {PAD_SELECT, PAD_SELECT}, {PAD_START, PAD_START},
    {PAD_UP, PAD_UP}, {PAD_RIGHT, PAD_RIGHT},
    {PAD_DOWN, PAD_DOWN}, {PAD_LEFT, PAD_LEFT},
    {0x0100, PAD_NEXT_ITEM}, {0x0200, PAD_PREVIOUS_ITEM},
    {0x0400, PAD_LOOK}, {0x0800, PAD_CROUCH},
    {0x2000, PAD_USE_ITEM}, {0x4000, PAD_SPECIAL},
    {0x1000, PAD_JUMP}, {0x8000, PAD_ATTACK}, {0, 0}
};

PadButtonMap GamePadButtonMapping2[15] = {
    {PAD_SELECT, PAD_SELECT}, {PAD_START, PAD_START},
    {PAD_UP, PAD_UP}, {PAD_RIGHT, PAD_RIGHT},
    {PAD_DOWN, PAD_DOWN}, {PAD_LEFT, PAD_LEFT},
    {0x0100, PAD_NEXT_ITEM}, {0x0200, PAD_PREVIOUS_ITEM},
    {0x0800, PAD_LOOK}, {0x0400, PAD_CROUCH},
    {0x1000, PAD_USE_ITEM}, {0x8000, PAD_SPECIAL},
    {0x4000, PAD_JUMP}, {0x2000, PAD_ATTACK}, {0, 0}
};

PadButtonMap GamePadButtonMapping3[15] = {
    {PAD_SELECT, PAD_SELECT}, {PAD_START, PAD_START},
    {PAD_UP, PAD_UP}, {PAD_RIGHT, PAD_RIGHT},
    {PAD_DOWN, PAD_DOWN}, {PAD_LEFT, PAD_LEFT},
    {0x0400, PAD_NEXT_ITEM}, {0x0800, PAD_PREVIOUS_ITEM},
    {0x0200, PAD_LOOK}, {0x0100, PAD_CROUCH},
    {0x8000, PAD_USE_ITEM}, {0x4000, PAD_SPECIAL},
    {0x1000, PAD_JUMP}, {0x2000, PAD_ATTACK}, {0, 0}
};
