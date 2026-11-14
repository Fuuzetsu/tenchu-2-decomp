#include "actor.h"

void SetActorWeapon(Actor *actor, short mode)
{
    Actor *saved = CurrentActor;

    CurrentActor = actor;
    EquipCurrentActorWeapon(mode);
    CurrentActor = saved;
}
