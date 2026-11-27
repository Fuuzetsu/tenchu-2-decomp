#include "item.h"

/* Packed cell coordinates become world coordinates as (value - 127) * 1000
 * + 500. Item ownership is checked separately in the selected character's
 * saved stock; 255 means the item has not yet been unlocked. */
MissionItemPlacement MissionItemPlacements[24] = {
    {147, 123, 138, ITEM_ANTIDOTE},
    {148, 125, 179, ITEM_ANTIDOTE},
    {176, 127, 121, ITEM_ANTIDOTE},
    {104, 124, 120, ITEM_BREATH_RESTORE},
    {103, 123, 156, ITEM_BREATH_RESTORE},
    {136, 125, 175, ITEM_BREATH_RESTORE},
    {107, 115, 112, ITEM_GRENADE},
    {135, 128, 120, ITEM_GRENADE},
    {121, 128, 126, ITEM_GRENADE},
    {154, 115, 107, ITEM_SMOKE_BOMB},
    {108, 124, 162, ITEM_SMOKE_BOMB},
    {143, 126, 132, ITEM_SMOKE_BOMB},
    {91, 100, 133, ITEM_POISONED_RICE},
    {143, 127, 183, ITEM_POISONED_RICE},
    {102, 125, 143, ITEM_POISONED_RICE},
    {92, 127, 52, ITEM_POISON_DART},
    {172, 117, 116, ITEM_POISON_DART},
    {138, 135, 67, ITEM_POISON_DART},
    {159, 111, 129, ITEM_CONFUSION_POWDER},
    {102, 115, 100, ITEM_CONFUSION_POWDER},
    {148, 127, 28, ITEM_CONFUSION_POWDER},
    {98, 115, 87, ITEM_MINE},
    {227, 120, 75, ITEM_MINE},
    {127, 103, 25, ITEM_MINE}
};

/* One row per map, with Rikimaru, Ayame and Tatsumaru columns. A value of
 * 127 skips the primary placement. Map 13 / Tatsumaru also checks record 5
 * independently, after the primary placement's callbacks. */
unsigned char MissionItemIndices[24][3] = {
    {127, 127, 127}, /* 00 */
    {127, 127, 127}, /* 01 */
    {0, 1, 127},     /* 02 */
    {0, 1, 127},     /* 03 */
    {9, 7, 2},       /* 04 */
    {9, 7, 2},       /* 05 */
    {9, 7, 2},       /* 06 */
    {9, 7, 2},       /* 07 */
    {6, 16, 20},     /* 08 */
    {12, 127, 127},  /* 09 */
    {127, 4, 127},   /* 10 */
    {127, 13, 127},  /* 11 */
    {127, 127, 14},  /* 12 */
    {3, 127, 17},    /* 13 */
    {127, 10, 8},    /* 14 */
    {15, 127, 127},  /* 15 */
    {127, 127, 127}, /* 16 */
    {21, 127, 11},   /* 17 */
    {127, 22, 127},  /* 18 */
    {18, 19, 127},   /* 19 */
    {9, 7, 2},       /* 20 */
    {127, 127, 127}, /* 21 */
    {127, 127, 127}, /* 22 */
    {127, 127, 23}   /* 23 */
};
