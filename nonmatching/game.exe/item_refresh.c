#include "actor_control.h"
#include "item.h"

void RefreshActorItemSelection(Actor *actor)
{
    int previous = actor->inventory[actor->selected];

    if (previous) {
        SelectActorItem(actor, 0);
        previous = 1;
    }
    SelectActorItem(actor, previous);
}
