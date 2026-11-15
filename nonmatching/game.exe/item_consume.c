#include "actor_control.h"
#include "item.h"

int ConsumeActorItem(Actor *actor)
{
    unsigned char item = actor->selected;

    if (item & 0x80)
        return 1;
    else if (actor->inventory[item])
    {
        if (item)
            actor->inventory[item]--;
        actor->active_item = actor->selected;
    }
    else
    {
        if (actor == PlayerActor)
            PlayActorSound(actor->position, 6);
        return 1;
    }
    return 0;
}
