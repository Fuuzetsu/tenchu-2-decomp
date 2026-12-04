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
        if (CurrentAction == ACTOR_ACTION_JUMP_TURN)
            return;
        ControlCurrentActorLedge();
        return;
    }
    switch (CurrentAction)
    {
    case ACTOR_ACTION_FALL:
        ControlCurrentActorLedge();
        return;
    case ACTOR_ACTION_GRAPPLE_PULL:
    case ACTOR_ACTION_ATTACK_AIR:
    case ACTOR_ACTION_HURT_LAUNCH_BACKWARD:
    case ACTOR_ACTION_HURT_LAUNCH_FORWARD:
        return;
    }
    if (CurrentActor->terrain.height > (short)CurrentActor->height * 2)
    {
        if (CurrentActor->health == 0 && CurrentActor->terrain.height < 101)
            CurrentActorVelocity->vy = 0;
        else
        {
            ChangeCurrentActorAction(CurrentAction = ACTOR_ACTION_FALL, CurrentActionSpeed = 0);
            if (state == ACTOR_STATE_WALL)
            {
                CurrentActorMotion->mask = MOTION_MASK_ALL;
                CurrentActorMotion->count = -5;
            }
        }
    }
}
