#include "pad.h"

/* Physical packet mask -> normalized game mask, followed by a zero sentinel. */
PadButtonMap GamePadButtonMapping[15] = {
    {0x0001, 0x0001}, {0x0008, 0x0008},
    {PAD_UP, PAD_UP}, {PAD_RIGHT, PAD_RIGHT},
    {PAD_DOWN, PAD_DOWN}, {PAD_LEFT, PAD_LEFT},
    {0x0100, PAD_NEXT_ITEM}, {0x0200, PAD_PREVIOUS_ITEM},
    {0x0400, PAD_LOOK}, {0x0800, PAD_CROUCH},
    {0x1000, PAD_USE_ITEM}, {0x2000, PAD_SPECIAL},
    {0x4000, PAD_JUMP}, {0x8000, PAD_ATTACK}, {0, 0}
};

PadButtonMap GamePadButtonMapping1[15] = {
    {0x0001, 0x0001}, {0x0008, 0x0008},
    {PAD_UP, PAD_UP}, {PAD_RIGHT, PAD_RIGHT},
    {PAD_DOWN, PAD_DOWN}, {PAD_LEFT, PAD_LEFT},
    {0x0100, PAD_NEXT_ITEM}, {0x0200, PAD_PREVIOUS_ITEM},
    {0x0400, PAD_LOOK}, {0x0800, PAD_CROUCH},
    {0x2000, PAD_USE_ITEM}, {0x4000, PAD_SPECIAL},
    {0x1000, PAD_JUMP}, {0x8000, PAD_ATTACK}, {0, 0}
};

PadButtonMap GamePadButtonMapping2[15] = {
    {0x0001, 0x0001}, {0x0008, 0x0008},
    {PAD_UP, PAD_UP}, {PAD_RIGHT, PAD_RIGHT},
    {PAD_DOWN, PAD_DOWN}, {PAD_LEFT, PAD_LEFT},
    {0x0100, PAD_NEXT_ITEM}, {0x0200, PAD_PREVIOUS_ITEM},
    {0x0800, PAD_LOOK}, {0x0400, PAD_CROUCH},
    {0x1000, PAD_USE_ITEM}, {0x8000, PAD_SPECIAL},
    {0x4000, PAD_JUMP}, {0x2000, PAD_ATTACK}, {0, 0}
};

PadButtonMap GamePadButtonMapping3[15] = {
    {0x0001, 0x0001}, {0x0008, 0x0008},
    {PAD_UP, PAD_UP}, {PAD_RIGHT, PAD_RIGHT},
    {PAD_DOWN, PAD_DOWN}, {PAD_LEFT, PAD_LEFT},
    {0x0400, PAD_NEXT_ITEM}, {0x0800, PAD_PREVIOUS_ITEM},
    {0x0200, PAD_LOOK}, {0x0100, PAD_CROUCH},
    {0x8000, PAD_USE_ITEM}, {0x4000, PAD_SPECIAL},
    {0x1000, PAD_JUMP}, {0x2000, PAD_ATTACK}, {0, 0}
};
