#include "item.h"

/* Trial has no mine placement, including calls from its retained item action. */
void *PlaceActorMine(Actor *actor)
{
    return 0;
}

/* The retained trial item-dispatch entry also leaves the slot untouched. */
void ControlMine(ItemSlot *slot)
{
}
