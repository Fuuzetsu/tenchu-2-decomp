#include "actor_control.h"

short ControlCurrentActorWater(void)
{
    short restart = 0;

    if (CurrentActor->kind == ACTOR_KIND_SHARK)
        return 0;
    if (CurrentActor->health == 0)
    {
        if (CurrentAction == ACTOR_ACTION_DEATH_DROWN ||
            CurrentAction == ACTOR_ACTION_DEATH_ANIMAL_WATER)
            return 0;
        CurrentAction = (CurrentActor->kind & ACTOR_KIND_GROUP_MASK) == ACTOR_KIND_GROUP_ANIMAL ?
            ACTOR_ACTION_DEATH_ANIMAL_WATER : ACTOR_ACTION_DEATH_DROWN;
        CurrentActionSpeed = 1;
        ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed);
        CurrentActorMotion->count = CurrentActorMotion->motion->time - 1;
        SpawnCurrentActorSplash(ACTOR_SPLASH_LARGE);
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
            CurrentAction = ACTOR_ACTION_WATER_WADE_FORWARD;
            break;
        case ACTOR_ACTION_NORMAL_BACKWARD:
        case ACTOR_ACTION_READY_BACKWARD:
            CurrentAction = ACTOR_ACTION_WATER_WADE_BACKWARD;
            break;
        case ACTOR_ACTION_UNDERWATER_IDLE:
        case ACTOR_ACTION_UNDERWATER_STEER:
        case ACTOR_ACTION_UNDERWATER_TURN:
        case ACTOR_ACTION_UNDERWATER_STROKE:
        case ACTOR_ACTION_UNDERWATER_FAST_STROKE:
        case ACTOR_ACTION_UNDERWATER_PICKUP:
        case ACTOR_ACTION_WATER_HIDE:
        case ACTOR_ACTION_UNDERWATER_USE_BREATH_RESTORE:
            CurrentActorRotation->vx = 0;
        case ACTOR_ACTION_WATER_SURFACE:
        case ACTOR_ACTION_WATER_SWIM_FORWARD:
        case ACTOR_ACTION_WATER_IDLE:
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
        case ACTOR_ACTION_UNDERWATER_FAST_STROKE:
            if (!(CurrentInput & PAD_CROUCH))
            {
                CurrentAction = ACTOR_ACTION_WATER_JUMP_OUT;
                break;
            }
        case ACTOR_ACTION_UNDERWATER_STROKE:
            if (CurrentInput & PAD_CROUCH)
            {
                CurrentAction = ACTOR_ACTION_WATER_HIDE;
                CurrentActorRotation->vx = 0;
                break;
            }
        case ACTOR_ACTION_UNDERWATER_IDLE:
        case ACTOR_ACTION_UNDERWATER_STEER:
        case ACTOR_ACTION_UNDERWATER_TURN:
        case ACTOR_ACTION_UNDERWATER_PICKUP:
        case ACTOR_ACTION_UNDERWATER_USE_BREATH_RESTORE:
            CurrentAction = ACTOR_ACTION_WATER_SURFACE;
            break;
        case ACTOR_ACTION_WATER_SURFACE:
        case ACTOR_ACTION_WATER_SWIM_FORWARD:
        case ACTOR_ACTION_WATER_IDLE:
        case ACTOR_ACTION_WATER_JUMP_OUT:
        case ACTOR_ACTION_WATER_GRAPPLE_AIM:
        case ACTOR_ACTION_WATER_GRAPPLE_RELEASE:
        case ACTOR_ACTION_WATER_CLIMB_OUT:
        case ACTOR_ACTION_WATER_DIVE:
        case ACTOR_ACTION_WATER_ENTER:
        case ACTOR_ACTION_WATER_HIDE:
        case ACTOR_ACTION_JUMP_LONG:
        case ACTOR_ACTION_GRAPPLE_PULL:
        case ACTOR_ACTION_HURT_WATER_SURFACE:
            break;
        default:
            if (CurrentActor->state == ACTOR_STATE_WATER)
            {
                CurrentAction = ACTOR_ACTION_WATER_IDLE;
                restart = 1;
            }
            else if (CurrentActor->state == ACTOR_STATE_CROUCH)
            {
                PlayActorVoice(CurrentActor, ACTOR_SOUND_WATER_MOVE);
                CurrentAction = ACTOR_ACTION_WATER_HIDE;
            }
            else
            {
                CurrentActorPosition->vx += CurrentActorVelocity->vx * 2;
                CurrentActorPosition->vz += CurrentActorVelocity->vz * 2;
                CurrentAction = ACTOR_ACTION_WATER_ENTER;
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
        case ACTOR_ACTION_UNDERWATER_IDLE:
        case ACTOR_ACTION_UNDERWATER_STEER:
        case ACTOR_ACTION_UNDERWATER_TURN:
        case ACTOR_ACTION_UNDERWATER_STROKE:
        case ACTOR_ACTION_UNDERWATER_FAST_STROKE:
        case ACTOR_ACTION_UNDERWATER_PICKUP:
        case ACTOR_ACTION_UNDERWATER_USE_BREATH_RESTORE:
        case ACTOR_ACTION_WATER_DIVE:
        case ACTOR_ACTION_HURT_UNDERWATER:
            break;
        default:
            CurrentAction = ACTOR_ACTION_UNDERWATER_IDLE;
            break;
        }
        break;
    }
#ifdef TRIAL_ACTOR_WATER
    /* Trial forces kinds 0x10..0x1f with nonzero health into drowning. */
    if ((CurrentActor->kind & 0xf0) == 0x10 && CurrentActor->health != 0)
    {
        SpawnCurrentActorSplash(ACTOR_SPLASH_LARGE);
        CurrentAction = ACTOR_ACTION_DEATH_DROWN;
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
