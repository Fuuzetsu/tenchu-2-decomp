#include "actor.h"

short ChangeCurrentActorAction(short action, short speed_mode)
{
    if (CurrentActorMotion->action != action)
    {
        if (CurrentActor->state == ACTOR_STATE_ATTACK && CurrentActorMotion->loop < 1)
            SetActorWeaponContacts(CurrentActor, WEAPON_CONTACTS_STOP_TRAILS);
        if (UpdateMotion(CurrentActorMotion, action) < 0)
        {
            /* Guard alone falls back to idle; the drawn fallback is unchecked. */
            if (action != ACTOR_ACTION_READY_GUARD)
                return -1;
            action = ACTOR_ACTION_READY_IDLE;
            if (!(CurrentActor->flags & ACTOR_WEAPON_DRAWN))
            {
                action = ACTOR_ACTION_NORMAL_IDLE;
                if (UpdateMotion(CurrentActorMotion, ACTOR_ACTION_NORMAL_IDLE) < 0)
                    return -1;
            }
            else
                UpdateMotion(CurrentActorMotion, ACTOR_ACTION_READY_IDLE);
        }
        if (CurrentActor == PlayerActor)
            MissionStats->effort++;
        CurrentActor->state = action >> 8;
    }
    UpdateActorVelocity(speed_mode);
    return action;
}

short OverlayCurrentActorAction(short action)
{
    if (CurrentActorMotion->count >= 4)
        return -1;
    if (OverlayMotion(CurrentActorMotion, action, 0xe3e) < 0)
        return -1;
    CurrentAction = action;
    CurrentActorMotion->action = action;
    CurrentActor->state = action >> 8;
    CurrentActorMotion->loop = 0;
    return action;
}

short SetActorAction(Actor *actor, short action, short speed_mode)
{
    CurrentActorMotion = &actor->motion;
    CurrentActorRotation = actor->rotation;
    CurrentActor = actor;
    CurrentActorVelocity = &actor->velocity;
    return ChangeCurrentActorAction(action, speed_mode);
}

void UpdateActorVelocity(short mode)
{
    if (mode < 0)
        CurrentActorVelocity->vx = CurrentActorVelocity->vz = 0;
    else if (mode != 0)
        GetMoveSpeed(CurrentActorVelocity, CurrentActorMotion->motion->forward_speed,
                     CurrentActorMotion->motion->side_speed, CurrentActorRotation->vy);
}

void CommitActorRootPosition(void)
{
    VECTOR *position = GetModelWorldPoint(&CurrentActor->model->parts[0].coord, 0);

    CurrentActorPosition->vx = position->vx;
    CurrentActorPosition->vz = position->vz;
}
