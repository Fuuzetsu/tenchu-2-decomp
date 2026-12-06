#ifndef TENCHU2_ITEM_KIND_H
#define TENCHU2_ITEM_KIND_H

/* Campaign stock, carried inventory and HUD identities, distinct from the
 * ItemHandler dispatch indices. TRIAL substitutes a document and three scrolls
 * at four of these indices; those aliases are declared in trial_item.h.
 * Keep the original byte/short storage at consumers rather than enum fields. */
enum ItemKind {
    ITEM_GRAPPLE = 0,
    ITEM_HEALING_POTION = 1,
    ITEM_ANTIDOTE = 2,
    ITEM_BREATH_RESTORE = 3,
    ITEM_SHURIKEN = 4,
    ITEM_CALTROPS = 5,
    ITEM_GRENADE = 6,
    ITEM_MINE = 7,
    ITEM_POISON_DART = 8,
    ITEM_FIRE_ARROW = 9,
    ITEM_SMOKE_BOMB = 10,
    ITEM_POISONED_RICE = 11,
    ITEM_COLORED_RICE = 12,
    ITEM_INVISIBILITY = 13,
    ITEM_CONFUSION_POWDER = 14,
    ITEM_HEALING_RICE = 15,
    ITEM_TELEPORT = 16,
    ITEM_FIRE_BREATH = 17,
    ITEM_SLEEPING_BOMB = 18,
    ITEM_ARMOR = 19,
    ITEM_RESURRECTION = 20,
    ITEM_INVENTORY_COUNT = 21
};

/* Selection uses the high bit as its invalid marker, not a range check against
 * the inventory size. Preserve the original unchecked lower-seven-bit values. */
enum {
    ITEM_SELECTION_INVALID = 0x80,
    ITEM_NO_SELECTION = 0xff
};

enum {
    ITEM_STOCK_SLOTS = 30,
    ITEM_STOCK_UNAVAILABLE = 255,
    ITEM_STOCK_LIMIT = 99
};

#endif
