#include "item.h"

void ControlEmbeddedArrow(ItemSlot *slot)
{
    ItemObject *object = &slot->object;

    if (object->ticks++ > 150)
        RemoveItem(slot);
    object->part.coord.flg = 0;
    DrawItem(slot);
}
