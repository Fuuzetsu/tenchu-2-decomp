#include "actor_damage.h"
#include "item.h"

/* Trial retains both revival-item calls, but has no resurrection effect. */
void *ResurrectActor(Actor *actor, Actor *attacker)
{
    return 0;
}

/* The retained trial item-dispatch entry also leaves the slot untouched. */
void ControlResurrection(ItemSlot *slot)
{
}
