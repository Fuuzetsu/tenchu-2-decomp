#include "actor.h"

/* Destination inventory slots for the six ActorLootDefinition amounts. */
unsigned char ActorLootItems[ACTOR_LOOT_COLUMN_COUNT] = {
    ITEM_SHURIKEN, ITEM_CALTROPS, ITEM_GRENADE,
    ITEM_SMOKE_BOMB, ITEM_ANTIDOTE, ITEM_POISON_DART
};
