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
        (CurrentActor->state == ACTOR_STATE_WATER || CurrentActor->breath != 100))
    {
        switch (CurrentActorMotion->action)
        {
        case 0xb08:
            break;
        case 0xa04:
        case 0xa16:
            if (CurrentActor->breath != 0)
                CurrentActor->breath--;
            /* These hurt actions also perform the periodic underwater drain. */
        case 0x530:
        case 0x531:
        case 0x532:
        case 0x533:
        case 0x534:
        case 0x535:
            interval = 10;
            if (CurrentActorMotion->action == 0x534)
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
                    ChangeCurrentActorAction(CurrentAction = 0xb08, CurrentActionSpeed = 1);
                }
            }
            break;
        default:
            if (GameTick % 3 == 0 && ++CurrentActor->breath > 99)
                CurrentActor->breath = 100;
            break;
        }
    }
    if (CurrentActor == CameraActor)
    {
        if (ConcealmentMode == 3)
            CurrentInput = 0;
        if (CameraMode == CAMERA_ITEM_AIM || CameraMode == CAMERA_LOOK)
            CurrentInput &= ~PAD_DIRECTIONS;
        if ((((CurrentInput & PAD_NEXT_ITEM) && (~CurrentActor->pad.previous & PAD_NEXT_ITEM)) ||
             ((CurrentInput & PAD_PREVIOUS_ITEM) && (~CurrentActor->pad.previous & PAD_PREVIOUS_ITEM))) &&
            CurrentActor->state != ACTOR_STATE_DEATH && CurrentActor->state != ACTOR_STATE_HURT &&
            CurrentActor->state != ACTOR_STATE_ITEM && CurrentActorMotion->action != 0x514)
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
