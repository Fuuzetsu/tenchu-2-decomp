#include "actor_control.h"
#include "item.h"

int ConsumeActorItem(Actor *actor)
{
    int index = actor->selected;
    unsigned char item = index;

    if (index & ITEM_SELECTION_INVALID)
        return 1;
    else if (actor->inventory[index]) {
        if (item != ITEM_GRAPPLE)
            actor->inventory[index]--;
        actor->active_item = actor->selected;
    } else {
        if (actor == PlayerActor)
            PlayActorSound(actor->position, ACTOR_SOUND_ITEM_UNAVAILABLE);
        return 1;
    }
    return 0;
}
