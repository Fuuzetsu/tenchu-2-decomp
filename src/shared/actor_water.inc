#include "actor_control.h"

short ControlCurrentActorWater(void)
{
    short restart = 0;

    if (CurrentActor->kind == 0x75)
        return 0;
    if (CurrentActor->health == 0)
    {
        if (CurrentAction == 0xb08 || CurrentAction == 0xb0a)
            return 0;
        CurrentAction = (CurrentActor->kind & 0xf0) == 0x70 ? 0xb0a : 0xb08;
        CurrentActionSpeed = 1;
        ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed);
        CurrentActorMotion->count = CurrentActorMotion->motion->time - 1;
        SpawnCurrentActorSplash(1);
        return 1;
    }
    switch (CurrentWaterDepth)
    {
    case WATER_SHALLOW:
        if (CurrentActor->state == ACTOR_STATE_WATER)
            goto recover;
        break;
    case WATER_WADING:
        switch (CurrentAction)
        {
        case ACTOR_ACTION_NORMAL_FORWARD:
        case ACTOR_ACTION_READY_FORWARD:
            CurrentAction = 0x500;
            break;
        case ACTOR_ACTION_NORMAL_BACKWARD:
        case ACTOR_ACTION_READY_BACKWARD:
            CurrentAction = 0x501;
            break;
        case 0x530:
        case 0x531:
        case 0x532:
        case 0x533:
        case 0x534:
        case 0x535:
        case 0x536:
        case 0x537:
            CurrentActorRotation->vx = 0;
        case 0x510:
        case 0x511:
        case 0x512:
recover:
            RecoverCurrentActor();
            restart = 1;
            CurrentActorPosition->vy = CurrentWaterBottom;
            break;
        }
        break;
    case WATER_SWIMMING:
        switch (CurrentAction)
        {
        case 0x534:
            if (!(CurrentInput & PAD_CROUCH))
            {
                CurrentAction = 0x513;
                break;
            }
        case 0x533:
            if (CurrentInput & PAD_CROUCH)
            {
                CurrentAction = 0x536;
                CurrentActorRotation->vx = 0;
                break;
            }
        case 0x530:
        case 0x531:
        case 0x532:
        case 0x535:
        case 0x537:
            CurrentAction = 0x510;
            break;
        case 0x510:
        case 0x511:
        case 0x512:
        case 0x513:
        case 0x514:
        case 0x515:
        case 0x520:
        case 0x521:
        case 0x522:
        case 0x536:
        case ACTOR_ACTION_JUMP_LONG:
        case ACTOR_ACTION_GRAPPLE_PULL:
        case 0xa16:
            break;
        default:
            if (CurrentActor->state == ACTOR_STATE_WATER)
            {
                CurrentAction = 0x512;
                restart = 1;
            }
            else if (CurrentActor->state == ACTOR_STATE_CROUCH)
            {
                PlayActorVoice(CurrentActor, 26);
                CurrentAction = 0x536;
            }
            else
            {
                CurrentActorPosition->vx += CurrentActorVelocity->vx * 2;
                CurrentActorPosition->vz += CurrentActorVelocity->vz * 2;
                CurrentAction = 0x522;
                if (CurrentActor == PlayerActor)
                    CameraMode = CAMERA_NORMAL;
            }
            break;
        }
        CurrentActorPosition->vy = CurrentWaterSurface;
        CurrentActorVelocity->vy = 0;
        break;
    case WATER_SUBMERGED:
        switch (CurrentAction)
        {
        case 0x530:
        case 0x531:
        case 0x532:
        case 0x533:
        case 0x534:
        case 0x535:
        case 0x537:
        case 0x521:
        case 0xa04:
            break;
        default:
            CurrentAction = 0x530;
            break;
        }
        break;
    }
#ifdef TRIAL_ACTOR_WATER
    /* Trial forces kinds 0x10..0x1f with nonzero health into drowning. */
    if ((CurrentActor->kind & 0xf0) == 0x10 && CurrentActor->health != 0)
    {
        SpawnCurrentActorSplash(1);
        CurrentAction = 0xb08;
        CurrentActionSpeed = 1;
        ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed);
        CurrentActor->health = 0;
    }
#endif
    if (CurrentActorMotion->action != CurrentAction)
    {
        CurrentActor->height = GetModelDimensions(CurrentActor->model)->vy + 200;
        ChangeCurrentActorAction(CurrentAction, 1);
        if (restart)
            CurrentActorMotion->count = 0;
        return 1;
    }
    return 0;
}
