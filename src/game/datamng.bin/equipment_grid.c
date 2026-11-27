#include "mission_scenario.h"

/* Screen position, up/down/left/right neighbors, inventory item and name tile.
 * Neighbor -1 blocks that direction; the name tile is not the inventory ID. */
EquipmentCell EquipmentCells[19] = {
    {-107, -56, -1, 6, 5, 1, ITEM_HEALING_POTION, 1},
    {-37, -50, -1, 7, 0, 2, ITEM_ANTIDOTE, 2},
    {20, -41, -1, 9, 1, 3, ITEM_BREATH_RESTORE, 3},
    {79, -58, -1, 10, 2, 4, ITEM_SHURIKEN, 0},
    {116, -41, -1, 11, 3, 12, ITEM_CALTROPS, 4},
    {-134, -10, 0, 13, -1, 6, ITEM_GRENADE, 5},
    {-75, -31, 0, 13, 5, 7, ITEM_MINE, 6},
    {-48, -7, 1, 14, 6, 8, ITEM_POISON_DART, 7},
    {-18, -12, 1, 15, 7, 9, ITEM_FIRE_ARROW, 8},
    {21, -9, 2, 16, 8, 10, ITEM_SMOKE_BOMB, 9},
    {65, -15, 3, 16, 9, 11, ITEM_POISONED_RICE, 13},
    {100, -12, 4, 17, 10, 12, ITEM_COLORED_RICE, 14},
    {133, -9, 4, 18, 11, -1, ITEM_INVISIBILITY, 15},
    {-102, 14, 6, -1, 5, 14, ITEM_CONFUSION_POWDER, 16},
    {-64, 25, 7, -1, 13, 15, ITEM_TELEPORT, 17},
    {-17, 29, 8, -1, 14, 16, ITEM_FIRE_BREATH, 18},
    {41, 19, 10, -1, 15, 17, ITEM_SLEEPING_BOMB, 10},
    {79, 29, 11, -1, 16, 18, ITEM_ARMOR, 11},
    {108, 26, 12, -1, 17, 12, ITEM_RESURRECTION, 12},
};

/* Raw pad snapshots, newest first; equipment selection does not apply the
 * gameplay button mapping. Preserve releases and held-button combinations. */
short EquipmentUnlockCommand[17] = {
    0x0000, 0x0400, 0x1400, 0x5400, 0x1400, 0x1440,
    0x1400, 0x1440, 0x1400, (short)0x9400, 0x1400, 0x1480,
    0x1400, 0x3400, 0x1400, 0x1420, 0x1400,
};
short EquipmentRefillCommand[7] = {
    0x3810, 0x3800, 0x3880, 0x3800, 0x3840, 0x3800,
    0x3820,
};
