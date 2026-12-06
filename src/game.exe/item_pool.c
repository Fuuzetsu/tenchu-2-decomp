#include "item.h"

void *memset(void *destination, int value, unsigned int size);

void ResetItems(void)
{
    int i;

    ItemResetPending = 1;
    for (i = 0; i < ITEM_SLOT_COUNT; i++) {
        ItemStorage[i].handler = ITEM_HANDLER_UNASSIGNED;
        ItemFreeSlots[i] = &ItemStorage[i];
    }
    ItemList.next = 0;
    ItemFreeCursor = ItemFreeSlots;
    for (i = ITEM_MARKER_COUNT - 1; i >= 0; i--)
        ItemMarkerPositions[i] = 0;
}

ItemSlot *AllocateItem(void)
{
    ItemSlot *slot;

    if (ItemFreeCursor < ItemFreeSlots + ITEM_RECLAIM_AT)
        slot = *ItemFreeCursor++;
    else {
        SetModelPartCollision(&ItemList.next->object.part, 0);
        RemoveItem(ItemList.next);
        slot = AllocateItem();
    }
    /* Clear payload-sized bytes starting at the slot header, leaving
     * object.floor_height and object.trail untouched. */
    memset(slot, 0, sizeof(ItemObject));
    return slot;
}

void RegisterItem(ItemSlot *slot)
{
    ItemSlot *last = &ItemList;

    while (last->next)
        last = last->next;
    slot->next = 0;
    last->next = slot;
}

void RemoveItem(ItemSlot *slot)
{
    ItemSlot *current, *previous;

    if (slot) {
        current = &ItemList;
        while (previous = current, current = current->next) {
            if (current == slot) {
                previous->next = current->next;
                *--ItemFreeCursor = current;
                return;
            }
        }
    }
}
