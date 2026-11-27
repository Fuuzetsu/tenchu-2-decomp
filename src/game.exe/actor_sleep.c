#include "actor_ai.h"

int abs(int value);

short ThinkActorSleep(void)
{
    short input = 0;

    if (abs(CurrentActorPosition->vx - CurrentActor->home.vx) < 5000 &&
        abs(CurrentActorPosition->vz - CurrentActor->home.vz) < 5000 &&
        !(CurrentActor->flags & ACTOR_POISONED))
    {
        if ((CurrentActorMotion->action == ACTOR_ACTION_NORMAL_IDLE ||
             CurrentActorMotion->action == ACTOR_ACTION_READY_IDLE) &&
            CurrentActorMotion->loop > 0 && !ActorAlertTimer)
            ChangeCurrentActorAction(ACTOR_ACTION_SLEEP, 1);
    }
    else if (CurrentActorMotion->action == ACTOR_ACTION_NORMAL_IDLE ||
             CurrentActorMotion->action == ACTOR_ACTION_READY_IDLE)
    {
        if (CurrentActor->flags & ACTOR_POISONED)
            CurrentActorThinking->idle_wait = 0;
        else if (CurrentActorThinking->idle_wait > 450 && !ActorAlertTimer)
        {
            ChangeCurrentActorAction(ACTOR_ACTION_SLEEP, 1);
            CurrentActorThinking->idle_wait = 0;
        }
        else
            CurrentActorThinking->idle_wait++;
    }

    if (CurrentActorMotion->action == ACTOR_ACTION_SLEEP)
    {
        if (ActorAlertTimer || (CurrentActor->flags & ACTOR_SOLID_CONTACT))
        {
            CurrentActor->destination = *CurrentActor->position;
            input = PAD_SPECIAL;
        }
        else
        {
            ActorVisibility = ACTOR_SIGHT_UNSEEN;
            CurrentActorThinking->visibility = ACTOR_SIGHT_UNSEEN;
        }
    }
    else
        input = ThinkActorLookAround();
    return input;
}
