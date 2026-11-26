#include "actor_ai.h"
#include "audio.h"
#include "model_draw.h"

int rand(void);

void ControlCurrentActorNormal(void)
{
    short command;
    short material;

    if (UpdateCurrentActorStatus())
        return;
    if (CurrentActor->previous.vy - CurrentActorPosition->vy > 1000)
    {
        CurrentAction = 0x703;
        CurrentActionSpeed = 0;
        return;
    }
    switch (CurrentActorMotion->action)
    {
    case 0:
        PadCommands = ActorStandingCommands;
        command = GetCommand(&CurrentActor->pad);
        if (command != -1)
        {
            CurrentAction = command;
            CurrentActionSpeed = 1;
            return;
        }
        if (CurrentInput & 0x20)
        {
            CurrentAction = 1;
            CurrentActionSpeed = -1;
        }
        else if (CurrentInput & 0x80)
        {
            CurrentAction = 2;
            CurrentActionSpeed = -1;
        }
#if !TRIAL_ACTOR_CONTROLS
        if (!StoryState && CurrentMap == 8 &&
            CurrentActorPosition->vx / 1000 == 34 &&
            CurrentActorPosition->vz / 1000 == 23 &&
            CurrentActorPosition->vy / 1000 == -15 && CurrentActorMotion->loop == 5)
        {
            StoryState = 1;
            ModelDepthLimit = 0x6d6;
            PlayActorSound(0, 1);
        }
#endif
        break;
    case 1:
        if (CurrentInput & 0x20)
            CurrentActorRotation->vy += CurrentActor->turn;
        else
            goto stop_turning;
        goto turning_sound;
    case 2:
        if (!(CurrentInput & 0x80))
        {
        stop_turning:
            CurrentAction = 0;
            CurrentActionSpeed = 1;
        }
        else
            CurrentActorRotation->vy -= CurrentActor->turn;
    turning_sound:
        if (CurrentActorMotion->count == 1)
            PlayActorVoice(CurrentActor, 0x10);
        break;
    case 3:
        if (!(CurrentInput & 0x10))
        {
            CurrentAction = 0;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & 0xa0)
        {
            SVECTOR *rotation = CurrentActorRotation;
            short turn;
            int delta, yaw;

            turn = CurrentActor->turn;
            if (CurrentActor == PlayerActor)
                turn /= 2;
            delta = turn;
            yaw = rotation->vy;
            rotation->vy = yaw + delta * (CurrentInput & 0x20 ? 1 : -1);
            UpdateActorVelocity(1);
        }
        if (CurrentActor->flags & ACTOR_TERRAIN_BLOCKED)
        {
            int y = CurrentActorPosition->vy;
            int height = CurrentActor->terrain.height;

            CurrentActorPosition->vy--;
            CurrentActor->terrain.height = (short)CurrentActor->height;
            if (ControlCurrentActorLedge())
                return;
            CurrentActorPosition->vy = y;
            CurrentActor->terrain.height = height;
        }
        break;
    case 4:
        if (!(CurrentInput & 0x40))
        {
            CurrentAction = 0;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & 0xa0)
        {
            int double_turn = CurrentActor->turn * 2;
            SVECTOR *rotation = CurrentActorRotation;
            int yaw = rotation->vy;

            rotation->vy = CurrentInput & 0x20 ? yaw + double_turn : yaw - double_turn;
            UpdateActorVelocity(1);
        }
        break;
    }
    if (CurrentActor->terrain.height <= (short)CurrentActor->height + 300 &&
        (unsigned short)CurrentActorMotion->action - 3U < 2 &&
        (!CurrentActorMotion->count || CurrentActorMotion->count == CurrentActorMotion->motion->time / 2))
    {
        material = CurrentActor->terrain.material & 0xf00;
#if !TRIAL_ACTOR_CONTROLS
        if (CurrentMap == 6 || CurrentMap == 8)
        {
            if (!(rand() & 3))
                material = 0x200;
            else
                PlayActorVoice(CurrentActor, 0x19);
        }
#endif
        switch (material)
        {
        case 0x200:
            if (CurrentActor->terrain.height <= (short)CurrentActor->height)
            {
                SpawnCurrentActorSplash(4);
                break;
            }
        case 0x400:
            if (CurrentActor == PlayerActor)
            {
                if (GetTerrainEffect(&CurrentActor->terrain) != 18)
                    goto footstep;
                SetActorAlertPosition(3, CurrentActorPosition);
                PlayActorSound(CurrentActorPosition, 3);
            }
            break;
        default:
        footstep:
            if (CurrentActor == PlayerActor)
                PlaySoundEffect(18, 42);
            else
                PlayActorVoice(CurrentActor, 0x11);
            break;
        }
    }
    if (((short)CurrentInput & 0x8000) && (~CurrentActor->pad.previous & 0x8000))
        StartCurrentActorAttack();
    else if (CurrentInput & 0x2000)
    {
        CurrentAction = 0x110;
        CurrentActionSpeed = 1;
    }
    else if (CurrentInput & 0x800)
    {
        CurrentAction = 0x200;
        CurrentActionSpeed = 1;
    }
    else if ((CurrentInput & 0x4000) && (~CurrentActor->pad.previous & 0x4000))
        StartCurrentActorJump();
    else if (CurrentInput & 0x1000)
        StartCurrentActorItem();
    else if (CurrentInput & 0x10)
    {
        CurrentAction = 3;
        CurrentActionSpeed = 1;
    }
    else if (CurrentInput & 0x40)
    {
        CurrentAction = 4;
        CurrentActionSpeed = 1;
    }
    if (!CurrentActorMotion->count && CurrentWaterDepth != -1)
        SpawnCurrentActorSplash(3);
}
