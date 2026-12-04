#include "actor_control.h"

void RecoverCurrentActor(void)
{
    switch (CurrentActor->state)
    {
    case ACTOR_STATE_NORMAL:
    case ACTOR_STATE_READY:
    case ACTOR_STATE_ATTACK:
        CommitActorRootPosition();
        break;
    }
    if (CurrentActor->health == 0)
    {
        CurrentAction = ACTOR_ACTION_DEATH_NORMAL;
        CurrentActionSpeed = 1;
    }
    else if ((CurrentInput & PAD_CROUCH) &&
             (short)CurrentActor->height >= CurrentActor->terrain.height)
    {
        CurrentAction = ACTOR_ACTION_CROUCH_IDLE;
        CurrentActionSpeed = 1;
    }
    else if (CurrentActor->flags & ACTOR_WEAPON_DRAWN)
    {
        CurrentAction = ACTOR_ACTION_READY_IDLE;
        CurrentActionSpeed = 1;
    }
    else
    {
        CurrentAction = ACTOR_ACTION_NORMAL_IDLE;
        CurrentActionSpeed = 1;
    }
    CurrentActorMotion->mask = MOTION_MASK_ALL;
    CurrentActorRotation->vx = CurrentActorRotation->vz = 0;
}
