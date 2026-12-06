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
 * 127 skips the primary placement. Secret harbor / Tatsumaru also checks record 5
 * independently, after the primary placement's callbacks. */
unsigned char MissionItemIndices[GAME_MAP_COUNT][3] = {
    {127, 127, 127}, /* GAME_MAP_TRAINING_VILLAGE */
    {127, 127, 127}, /* GAME_MAP_TRAINING_TEST */
    {0, 1, 127},     /* GAME_MAP_THIEVES_VILLAGE */
    {0, 1, 127},     /* GAME_MAP_BANDIT_VILLAGE */
    {9, 7, 2},       /* GAME_MAP_GOHDA_CASTLE */
    {9, 7, 2},       /* GAME_MAP_KEI_RESCUE */
    {9, 7, 2},       /* GAME_MAP_SHADOW_PURSUIT */
    {9, 7, 2},       /* map 07; identity unresolved */
    {6, 16, 20},     /* GAME_MAP_TODA_WAR_CAMP */
    {12, 127, 127},  /* GAME_MAP_DEMON_MOUNTAIN */
    {127, 4, 127},   /* GAME_MAP_KUBON_ISLAND */
    {127, 13, 127},  /* GAME_MAP_ISLAND_FORT */
    {127, 127, 14},  /* GAME_MAP_LABOR_SHORTAGE */
    {3, 127, 17},    /* GAME_MAP_SECRET_HARBOR */
    {127, 10, 8},    /* GAME_MAP_QUARANTINE_VILLAGE */
    {15, 127, 127},  /* GAME_MAP_TEMPLE_OF_DREAMS */
    {127, 127, 127}, /* GAME_MAP_CHERRY_TREE_HILL */
    {21, 127, 11},   /* GAME_MAP_NINJA_VILLAGE_RAID */
    {127, 22, 127},  /* GAME_MAP_BAMBOO_FOREST */
    {18, 19, 127},   /* GAME_MAP_KANSEN_CAVERNS */
    {9, 7, 2},       /* GAME_MAP_SEA_BATTLE_BRIEFING */
    {127, 127, 127}, /* GAME_MAP_SEA_BATTLE */
    {127, 127, 127}, /* GAME_MAP_FIRE_DEMON */
    {127, 127, 23}   /* GAME_MAP_FINAL_DAWN */
};
