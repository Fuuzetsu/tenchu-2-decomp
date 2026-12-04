#include "actor_control.h"
#include "item.h"

short CountActorItems(Actor *actor, short *kinds, int *quantity)
{
    int total = 0;
    short count = 0;
    int i;

    for (i = 0; i < ITEM_INVENTORY_COUNT; i++) {
        if (actor->inventory[i]) {
            count++;
            total += actor->inventory[i];
        }
    }
    if (kinds)
        *kinds = count;
    if (quantity)
        *quantity = total;
    return count;
}

unsigned char FindActorItem(Actor *actor, unsigned char current, int count, int previous)
{
    int i, item;

    if (!count)
        return current;
    if (!previous) {
        for (i = 1; i <= ITEM_INVENTORY_COUNT; i++) {
            item = (current + i) % ITEM_INVENTORY_COUNT;
            if (actor->inventory[item] && --count == 0)
                return item;
        }
    } else {
        for (i = ITEM_INVENTORY_COUNT - 1; i >= 0; i--) {
            item = (current + i) % ITEM_INVENTORY_COUNT;
            if (actor->inventory[item] && --count == 0)
                return item;
        }
    }
    return ITEM_NO_SELECTION;
}

void SelectActorItem(Actor *actor, int previous)
{
    int maximum;
    int old_item, new_item;

    if (actor->selected & ITEM_SELECTION_INVALID)
        return;
    old_item = actor->selected;
    maximum = CountActorItems(actor, 0, 0) - 1;
    actor->selected = FindActorItem(actor, actor->selected, 1, previous);
    if (actor->selected & ITEM_SELECTION_INVALID)
        return;
    if (actor != PlayerActor)
        return;
    new_item = actor->selected;
    ItemIcons[old_item].r = ItemIcons[old_item].g = ItemIcons[old_item].b = 96;
    if (!previous) {
        if (maximum < ITEM_HUD_VISIBLE_COUNT) {
            if (actor->inventory[old_item])
                ItemSelectionRow++;
            if (ItemSelectionRow > maximum)
                ItemSelectionRow = 0;
        } else if (actor->inventory[old_item] && ItemSelectionRow < ITEM_HUD_VISIBLE_COUNT - 1)
            ItemSelectionRow++;
    } else {
        if (maximum < ITEM_HUD_VISIBLE_COUNT) {
            ItemSelectionRow--;
            if (ItemSelectionRow < 0)
                ItemSelectionRow = maximum;
        } else if (ItemSelectionRow > 0)
            ItemSelectionRow--;
    }
    if (ItemSelectionRow > maximum)
        ItemSelectionRow = maximum;
    ItemIcons[new_item].r = ItemIcons[new_item].g = ItemIcons[new_item].b = 128;
}
