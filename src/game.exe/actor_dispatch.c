#include "actor_control.h"

int DispatchCurrentActorState(void)
{
    short interval;

    CurrentInput = CurrentActor->pad.buttons;
    CurrentAction = CurrentActorMotion->action;
    CurrentActionSpeed = 0;
    if (CurrentActor->flags & ACTOR_ATTACK_CONTACT)
        ControlCurrentActorDamage();
    else if (CurrentActor->flags & ACTOR_AIRBORNE)
        ControlCurrentActorFalling();
    else if ((CurrentActor->flags & ACTOR_IN_WATER) && ControlCurrentActorWater())
        return 0;

    if (CurrentActor == PlayerActor &&
        (CurrentActor->state == ACTOR_STATE_WATER || CurrentActor->breath != ACTOR_BREATH_MAX))
    {
        switch (CurrentActorMotion->action)
        {
        case ACTOR_ACTION_DEATH_DROWN:
            break;
        case ACTOR_ACTION_HURT_UNDERWATER:
        case ACTOR_ACTION_HURT_WATER_SURFACE:
            if (CurrentActor->breath != 0)
                CurrentActor->breath--;
            /* These hurt actions also perform the periodic underwater drain. */
        case ACTOR_ACTION_UNDERWATER_IDLE:
        case ACTOR_ACTION_UNDERWATER_STEER:
        case ACTOR_ACTION_UNDERWATER_TURN:
        case ACTOR_ACTION_UNDERWATER_STROKE:
        case ACTOR_ACTION_UNDERWATER_FAST_STROKE:
        case ACTOR_ACTION_UNDERWATER_PICKUP:
            interval = 10;
            if (CurrentActorMotion->action == ACTOR_ACTION_UNDERWATER_FAST_STROKE)
                interval = 6;
            if (CurrentActor->breath != 0)
            {
                if (GameTick % interval == 0)
                    CurrentActor->breath--;
                if (CurrentActor->breath != 0)
                    break;
            }
            if (GameTick % 3 == 0)
            {
                SetPadVibration(0, 1, (CurrentActor->max_health - CurrentActor->health) * 2, 5);
                if (--CurrentActor->health <= 0)
                {
                    CurrentActor->health = 0;
                    CurrentActor->height = GetModelDimensions(CurrentActor->model)->vy + 200;
                    ChangeCurrentActorAction(CurrentAction = ACTOR_ACTION_DEATH_DROWN, CurrentActionSpeed = 1);
                }
            }
            break;
        default:
            if (GameTick % 3 == 0 && ++CurrentActor->breath > ACTOR_BREATH_MAX - 1)
                CurrentActor->breath = ACTOR_BREATH_MAX;
            break;
        }
    }
    if (CurrentActor == CameraActor)
    {
        if (ConcealmentMode == CONCEALMENT_RESURRECTING)
            CurrentInput = 0;
        if (CameraMode == CAMERA_ITEM_AIM || CameraMode == CAMERA_LOOK)
            CurrentInput &= ~PAD_DIRECTIONS;
        if ((((CurrentInput & PAD_NEXT_ITEM) && (~CurrentActor->pad.previous & PAD_NEXT_ITEM)) ||
             ((CurrentInput & PAD_PREVIOUS_ITEM) && (~CurrentActor->pad.previous & PAD_PREVIOUS_ITEM))) &&
            CurrentActor->state != ACTOR_STATE_DEATH && CurrentActor->state != ACTOR_STATE_HURT &&
            CurrentActor->state != ACTOR_STATE_ITEM && CurrentActorMotion->action != ACTOR_ACTION_WATER_GRAPPLE_AIM)
        {
            SelectActorItem(CurrentActor, (((unsigned short)CurrentInput >> 8) ^ 1) & 1);
            PlayActorSound(0, 5);
        }
    }
    ActorStateHandlers[CurrentActor->state]();
    if (CurrentActorMotion->action != CurrentAction || CurrentActionSpeed != 0)
        ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed);
    return 0;
}
