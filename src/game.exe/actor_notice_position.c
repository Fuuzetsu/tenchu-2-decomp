#include "actor_ai.h"

void SetActorAlertPosition(short cause, VECTOR *position)
{
    SetActorAlert(cause);
    ActorNoticePosition = *position;
    ActorNoticePosition.pad = 1;
}
