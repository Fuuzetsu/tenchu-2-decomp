#include "item.h"

int RefundActorItem(Actor *actor)
{
    unsigned char item = actor->active_item;

    if (!(item & 0x80))
    {
        actor->selected = item;
        actor->inventory[item]++;
    }
    return 0;
}
