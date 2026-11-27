#include "actor_ai.h"

short ThinkActorPatrol(void)
{
    short input = 0;
    int x, z;

    x = PlayerActor->position->vx - CurrentActor->position->vx;
    z = PlayerActor->position->vz - CurrentActor->position->vz;
    /* Retail keeps this call even though the distance is unused. */
    SquareRoot0(x * x + z * z);
    if (!CurrentActorThinking->forced_input)
    {
        if ((CurrentActor->flags & ACTOR_WEAPON_DRAWN) && CurrentActor->health > 0)
            ChangeCurrentActorAction(ACTOR_ACTION_SHEATHE_WEAPON, 1);
        input = GetActorPatrolInput(CurrentActor);
    }
    return input;
}
