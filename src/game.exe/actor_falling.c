#include "actor_control.h"

void ControlCurrentActorFalling(void)
{
    short state = CurrentActor->state;

    switch (state)
    {
    case ACTOR_STATE_LEDGE:
        return;
    case ACTOR_STATE_CROUCH:
        if (CurrentActorMotion->loop == 0)
        {
            ControlCurrentActorLedge();
            return;
        }
        break;
    case ACTOR_STATE_JUMP:
        if (CurrentAction == 0x607)
            return;
        ControlCurrentActorLedge();
        return;
    }
    switch (CurrentAction)
    {
    case 0x702:
        ControlCurrentActorLedge();
        return;
    case 0x804:
    case 0x911:
    case 0xa21:
    case 0xa22:
        return;
    }
    if (CurrentActor->terrain.height > (short)CurrentActor->height * 2)
    {
        if (CurrentActor->health == 0 && CurrentActor->terrain.height < 101)
            CurrentActorVelocity->vy = 0;
        else
        {
            ChangeCurrentActorAction(CurrentAction = 0x702, CurrentActionSpeed = 0);
            if (state == ACTOR_STATE_WALL)
            {
                CurrentActorMotion->mask = -1;
                CurrentActorMotion->count = -5;
            }
        }
    }
}
