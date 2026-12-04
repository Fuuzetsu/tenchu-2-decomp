#include "actor_control.h"
#include "item.h"

void StartCurrentActorItem(void)
{
    int action = -1;

    if (ConcealmentMode && CurrentActor->selected)
    {
        if ((CurrentInput & PAD_USE_ITEM) && (~CurrentActor->pad.previous & PAD_USE_ITEM))
            PlayActorSound(0, ACTOR_SOUND_ITEM_UNAVAILABLE);
        return;
    }
    if (CurrentAction == ACTOR_ACTION_NORMAL_FORWARD ||
        CurrentAction == ACTOR_ACTION_READY_FORWARD)
    {
        if (CurrentActor->selected == ITEM_SHURIKEN)
            action = ACTOR_ACTION_RELEASE_THROW;
        else if (CurrentActor->selected == ITEM_CALTROPS)
            action = ACTOR_ACTION_DROP_CALTROPS;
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
            action = ACTOR_ACTION_AIM_THROW;
            break;
        case ITEM_CALTROPS:
            action = ACTOR_ACTION_DROP_CALTROPS;
            break;
#if !TRIAL_ACTOR_CONTROLS
        case ITEM_GRENADE:
        case ITEM_SMOKE_BOMB:
        case ITEM_SLEEPING_BOMB:
            action = ACTOR_ACTION_THROW_BOMB;
            break;
        case ITEM_POISONED_RICE:
            action = ACTOR_ACTION_THROW_RICE;
            break;
        case ITEM_MINE:
#endif
        case ITEM_COLORED_RICE:
            action = ACTOR_ACTION_PLACE_ITEM;
            break;
#if !TRIAL_ACTOR_CONTROLS
        case ITEM_HEALING_POTION:
        case ITEM_ANTIDOTE:
        case ITEM_HEALING_RICE:
            action = ACTOR_ACTION_USE_RESTORATIVE;
            break;
        case ITEM_INVISIBILITY:
            action = ACTOR_ACTION_USE_INVISIBILITY;
            break;
        case ITEM_POISON_DART:
        case ITEM_CONFUSION_POWDER:
            action = ACTOR_ACTION_BLOW_ITEM;
            break;
        case ITEM_FIRE_ARROW:
            action = ACTOR_ACTION_FIRE_ARROW;
            break;
        case ITEM_TELEPORT:
            action = ACTOR_ACTION_TELEPORT;
            break;
        case ITEM_FIRE_BREATH:
            action = ACTOR_ACTION_FIRE_BREATH;
            break;
        case ITEM_RESURRECTION:
            PlayActorSound(0, ACTOR_SOUND_ITEM_UNAVAILABLE);
#endif
        default:
            /* Consumption precedes this dispatch. The byte refund, including
             * its wrap, also covers TRIAL's smaller supported item set. */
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
