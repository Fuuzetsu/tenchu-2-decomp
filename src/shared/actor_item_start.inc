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
        if (CurrentActor->selected == 4)
            action = 0x803;
        else if (CurrentActor->selected == 5)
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
        case 0:
        case 4:
            action = 0x802;
            break;
        case 5:
            action = 0x806;
            break;
#if !TRIAL_ACTOR_CONTROLS
        case 6:
        case 10:
        case 18:
            action = 0x805;
            break;
        case 11:
            action = 0x807;
            break;
        case 7:
#endif
        case 12:
            action = 0x808;
            break;
#if !TRIAL_ACTOR_CONTROLS
        case 1:
        case 2:
        case 15:
            action = 0x809;
            break;
        case 13:
            action = 0x80a;
            break;
        case 8:
        case 14:
            action = 0x80b;
            break;
        case 9:
            action = 0x80c;
            break;
        case 16:
            action = 0x80d;
            break;
        case 17:
            action = 0x80e;
            break;
        case 20:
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
