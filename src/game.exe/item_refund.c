#include "item.h"

int RefundActorItem(Actor *actor)
{
    unsigned char item = actor->active_item;

    if (!(item & ITEM_SELECTION_INVALID))
    {
        actor->selected = item;
        actor->inventory[item]++;
    }
    return 0;
}
