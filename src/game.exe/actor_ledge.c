#include "actor_control.h"

void UpdateCurrentActorLedge(void)
{
    SVECTOR offset;
    int floors[2];
    int step;

    CurrentActorVelocity->vy = 0;
    if (CurrentInput & PAD_HORIZONTAL)
    {
        GetMoveSpeed(&offset, 0, (short)CurrentActor->width, CurrentActorRotation->vy);
        floors[0] = GetTerrainHeight(CurrentActorPosition->vx + offset.vx,
                                     CurrentActorPosition->vy - (short)CurrentActor->height,
                                     CurrentActorPosition->vz + offset.vz,
                                     TERRAIN_HEIGHT_SURFACE);
        floors[1] = GetTerrainHeight(CurrentActorPosition->vx - offset.vx,
                                     CurrentActorPosition->vy - (short)CurrentActor->height,
                                     CurrentActorPosition->vz - offset.vz,
                                     TERRAIN_HEIGHT_SURFACE);
        if (floors[0] <= CurrentActorPosition->vy || floors[0] == TERRAIN_MISSING)
            CurrentInput &= ~PAD_LEFT;
        if (floors[1] <= CurrentActorPosition->vy || floors[1] == TERRAIN_MISSING)
            CurrentInput &= ~PAD_RIGHT;
    }
    switch (CurrentActorMotion->action)
    {
    case ACTOR_ACTION_LEDGE_CATCH:
        if (CurrentActorMotion->loop > 0)
        {
            if (CurrentActor == PlayerActor)
            {
                CurrentAction = ACTOR_ACTION_LEDGE_HANG;
                CurrentActionSpeed = 1;
            }
            else
            {
                CurrentAction = ACTOR_ACTION_LEDGE_CLIMB;
                CurrentActionSpeed = 1;
            }
            if (CurrentActor == CameraActor && CameraMode == CAMERA_WAIT_RECOVERY)
                CameraMode = CAMERA_NORMAL;
        }
        break;
    case ACTOR_ACTION_LEDGE_HANG:
        step = LedgeCheckResult == LEDGE_GRIP_TERRAIN_EFFECT ? 5 : 30;
        if (GameTick % step == 0)
        {
            LedgeCheckResult = ControlCurrentActorLedge();
            if (!LedgeCheckResult)
                CurrentInput |= PAD_DOWN;
        }
        if (CurrentInput & PAD_DOWN)
        {
            int base_y = CurrentActorPosition->vy;
            step = base_y + 300;
            if ((short)CurrentActor->height <= 1700)
                step = base_y + 600;
            do
            {
                step += 100;
                CurrentActorPosition->vy = step;
            } while (ControlCurrentActorLedge());
            CurrentAction = ACTOR_ACTION_FALL;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & PAD_UP)
        {
            CurrentAction = ACTOR_ACTION_LEDGE_CLIMB;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & PAD_RIGHT)
        {
            CurrentAction = ACTOR_ACTION_LEDGE_SHIMMY_RIGHT;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & PAD_LEFT)
        {
            CurrentAction = ACTOR_ACTION_LEDGE_SHIMMY_LEFT;
            CurrentActionSpeed = 1;
        }
        break;
    /* Releasing either shimmy direction can overwrite a failed-grip fall. */
    case ACTOR_ACTION_LEDGE_SHIMMY_RIGHT:
        if (!ControlCurrentActorLedge())
        {
            CurrentAction = ACTOR_ACTION_FALL;
            CurrentActionSpeed = 1;
        }
        if (!(CurrentInput & PAD_RIGHT))
        {
            CurrentAction = ACTOR_ACTION_LEDGE_HANG;
            CurrentActionSpeed = 1;
        }
        if (CurrentActorMotion->count == CurrentActorMotion->motion->time / 2)
            PlayActorVoice(CurrentActor, ACTOR_SOUND_LEDGE);
        break;
    case ACTOR_ACTION_LEDGE_SHIMMY_LEFT:
        if (!ControlCurrentActorLedge())
        {
            CurrentAction = ACTOR_ACTION_FALL;
            CurrentActionSpeed = 1;
        }
        if (!(CurrentInput & PAD_LEFT))
        {
            CurrentAction = ACTOR_ACTION_LEDGE_HANG;
            CurrentActionSpeed = 1;
        }
        if (CurrentActorMotion->count == CurrentActorMotion->motion->time / 2)
            PlayActorVoice(CurrentActor, ACTOR_SOUND_LEDGE);
        break;
    case ACTOR_ACTION_LEDGE_CLIMB:
        if (CurrentActorMotion->loop > 0)
            RecoverCurrentActor();
        else if (CurrentActorMotion->count >= 0)
        {
            GetMoveSpeed(CurrentActorVelocity, CurrentActorMotion->count > 39 ? 120 : 0,
                         0, CurrentActorRotation->vy);
            if (CurrentActor->terrain.height > (short)CurrentActor->height)
                CurrentActorVelocity->vy = -35;
            else
            {
                CurrentActorVelocity->vx /= 2;
                CurrentActorVelocity->vz /= 2;
            }
        }
        else
            UpdateActorVelocity(-1);
        break;
    }
}
