#include "actor_control.h"
#include "item.h"

void StartCurrentActorItem(void)
{
    int action = -1;

    if (ConcealmentMode && CurrentActor->selected)
    {
        if ((CurrentInput & PAD_USE_ITEM) && (~CurrentActor->pad.previous & PAD_USE_ITEM))
            PlayActorSound(0, 6);
        return;
    }
    if (CurrentAction == 3 || CurrentAction == 0x103)
    {
        if (CurrentActor->selected == ITEM_SHURIKEN)
            action = 0x803;
        else if (CurrentActor->selected == ITEM_CALTROPS)
            action = 0x806;
        if (action != -1 && CurrentActor->inventory[CurrentActor->selected])
        {
            if (OverlayCurrentActorAction(action) < 0)
                return;
            ConsumeActorItem(CurrentActor);
            return;
        }
    }
    if ((CurrentInput & PAD_USE_ITEM) && (~CurrentActor->pad.previous & PAD_USE_ITEM) &&
        ConsumeActorItem(CurrentActor) == 0)
    {
        switch (CurrentActor->active_item)
        {
        case ITEM_GRAPPLE:
        case ITEM_SHURIKEN:
            action = 0x802;
            break;
        case ITEM_CALTROPS:
            action = 0x806;
            break;
#if !TRIAL_ACTOR_CONTROLS
        case ITEM_GRENADE:
        case ITEM_SMOKE_BOMB:
        case ITEM_SLEEPING_BOMB:
            action = 0x805;
            break;
        case ITEM_POISONED_RICE:
            action = 0x807;
            break;
        case ITEM_MINE:
#endif
        case ITEM_COLORED_RICE:
            action = 0x808;
            break;
#if !TRIAL_ACTOR_CONTROLS
        case ITEM_HEALING_POTION:
        case ITEM_ANTIDOTE:
        case ITEM_HEALING_RICE:
            action = 0x809;
            break;
        case ITEM_INVISIBILITY:
            action = 0x80a;
            break;
        case ITEM_POISON_DART:
        case ITEM_CONFUSION_POWDER:
            action = 0x80b;
            break;
        case ITEM_FIRE_ARROW:
            action = 0x80c;
            break;
        case ITEM_TELEPORT:
            action = 0x80d;
            break;
        case ITEM_FIRE_BREATH:
            action = 0x80e;
            break;
        case ITEM_RESURRECTION:
            PlayActorSound(0, 6);
#endif
        default:
            /* Trial refunds every item outside its smaller supported set. */
            CurrentActor->inventory[CurrentActor->active_item]++;
            return;
        }
        if (action >= 0)
        {
            CurrentAction = action;
            CurrentActionSpeed = 1;
            ChangeCurrentActorAction(action, 1);
        }
    }
}
