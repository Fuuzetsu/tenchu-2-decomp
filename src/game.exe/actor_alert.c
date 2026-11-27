#include "actor_ai.h"

void SetActorAlert(short duration_mode)
{
    if (duration_mode < 0)
        ActorAlertTimer = -duration_mode;
    else if (duration_mode == ACTOR_ALERT_HALF_DURATION)
        ActorAlertTimer = ActorAlertDurations[GameDifficulty - 1] >> 1;
    else if (duration_mode == ACTOR_ALERT_THREE_QUARTER_DURATION)
        ActorAlertTimer = (ActorAlertDurations[GameDifficulty - 1] * 3) >> 2;
    else
        ActorAlertTimer = ActorAlertDurations[GameDifficulty - 1];
}
