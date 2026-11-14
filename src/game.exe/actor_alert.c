#include "actor_ai.h"

void SetActorAlert(short cause)
{
    if (cause < 0)
        ActorAlertTimer = -cause;
    else if (cause == 1)
        ActorAlertTimer = ActorAlertDurations[GameDifficulty - 1] >> 1;
    else if (cause == 2)
        ActorAlertTimer = (ActorAlertDurations[GameDifficulty - 1] * 3) >> 2;
    else
        ActorAlertTimer = ActorAlertDurations[GameDifficulty - 1];
}
