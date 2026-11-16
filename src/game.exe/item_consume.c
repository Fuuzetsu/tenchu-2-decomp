#include "actor_control.h"
#include "item.h"

int ConsumeActorItem(Actor *actor)
{
    int index = actor->selected;
    unsigned char item = index;

    if (index & 0x80)
        return 1;
    else if (actor->inventory[index]) {
        if (item)
            actor->inventory[index]--;
        actor->active_item = actor->selected;
    } else {
        if (actor == PlayerActor)
            PlayActorSound(actor->position, 6);
        return 1;
    }
    return 0;
}
