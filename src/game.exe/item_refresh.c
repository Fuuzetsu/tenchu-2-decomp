#include "actor_control.h"
#include "item.h"

void RefreshActorItemSelection(Actor *actor)
{
    if (!actor->inventory[actor->selected]) {
        SelectActorItem(actor, 0);
    } else {
        SelectActorItem(actor, 0);
        SelectActorItem(actor, 1);
    }
}
