#include "actor_ai.h"

void SetActorAlertPosition(short duration_mode, VECTOR *position)
{
    SetActorAlert(duration_mode);
    ActorNoticePosition = *position;
    ActorNoticePosition.pad = 1;
}
