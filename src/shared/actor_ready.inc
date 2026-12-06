#include "actor_ai.h"
#include "audio.h"
#include "actor_damage.h"

int rand(void);

void ControlCurrentActorReady(void)
{
    short command, code;

    if ((code = UpdateCurrentActorStatus()))
        return;
    if (CurrentActor->previous.vy - CurrentActorPosition->vy > 1000)
    {
        CurrentAction = ACTOR_ACTION_LAND;
        CurrentActionSpeed = 0;
        return;
    }
    switch ((short)(CurrentActorMotion->action - ACTOR_ACTION_READY_BASE))
    {
    case ACTOR_ACTION_READY_IDLE - ACTOR_ACTION_READY_BASE:
        PadCommands = ActorStandingCommands;
        if ((command = GetCommand(&CurrentActor->pad)) == PAD_COMMAND_NONE)
        {
            PadCommands = ActorJumpingCommands;
            if ((command = GetCommand(&CurrentActor->pad)) != ACTOR_ACTION_ATTACK_FORWARD)
                command = PAD_COMMAND_NONE;
        }
        if (command != PAD_COMMAND_NONE)
        {
            CurrentAction = command;
            CurrentActionSpeed = 1;
            return;
        }
        if (CurrentInput & PAD_RIGHT)
        {
            CurrentAction = ACTOR_ACTION_READY_TURN_RIGHT;
            CurrentActionSpeed = -1;
        }
        else if (CurrentInput & PAD_LEFT)
        {
            CurrentAction = ACTOR_ACTION_READY_TURN_LEFT;
            CurrentActionSpeed = -1;
        }
        break;
    case ACTOR_ACTION_READY_TURN_RIGHT - ACTOR_ACTION_READY_BASE:
        if (CurrentInput & PAD_RIGHT)
            CurrentActorRotation->vy += CurrentActor->turn;
        else
            goto stop_turning;
        goto turning_sound;
    case ACTOR_ACTION_READY_TURN_LEFT - ACTOR_ACTION_READY_BASE:
        if (!(CurrentInput & PAD_LEFT))
        {
        stop_turning:
            CurrentAction = ACTOR_ACTION_READY_IDLE;
            CurrentActionSpeed = 1;
        }
        else
            CurrentActorRotation->vy -= CurrentActor->turn;
    turning_sound:
        if (CurrentActorMotion->count == 1)
            PlayActorVoice(CurrentActor, ACTOR_SOUND_TURN);
        break;
    case ACTOR_ACTION_READY_FORWARD - ACTOR_ACTION_READY_BASE:
        if (!(CurrentInput & PAD_UP))
        {
            CurrentAction = ACTOR_ACTION_READY_IDLE;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & PAD_HORIZONTAL)
        {
            SVECTOR *rotation = CurrentActorRotation;
            int turn = CurrentActor->turn / 2;
            int yaw = rotation->vy;

            rotation->vy = yaw + turn * (CurrentInput & PAD_RIGHT ? 1 : -1);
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
        if (!CurrentActorMotion->count && CurrentActor != PlayerActor &&
            !(CurrentActor->flags & ACTOR_AWARENESS_MASK))
        {
            CurrentAction = ACTOR_ACTION_SHEATHE_WEAPON;
            CurrentActionSpeed = 1;
        }
        break;
    case ACTOR_ACTION_READY_BACKWARD - ACTOR_ACTION_READY_BASE:
        if (!(CurrentInput & PAD_DOWN))
        {
            CurrentAction = ACTOR_ACTION_READY_IDLE;
            CurrentActionSpeed = 1;
        }
        else if (CurrentInput & PAD_HORIZONTAL)
        {
            int double_turn = CurrentActor->turn * 2;
            SVECTOR *rotation = CurrentActorRotation;
            int yaw = rotation->vy;

            rotation->vy = CurrentInput & PAD_RIGHT ? yaw + double_turn : yaw - double_turn;
            UpdateActorVelocity(1);
        }
        if (CurrentActorMotion->count == 1)
            PlayActorVoice(CurrentActor, ACTOR_SOUND_MOVEMENT_START);
        break;
    case ACTOR_ACTION_READY_GUARD - ACTOR_ACTION_READY_BASE:
        if (!(CurrentInput & PAD_SPECIAL))
#if TRIAL_ACTOR_CONTROLS
            goto recover;
#else
        {
        recover:
            RecoverCurrentActor();
            return;
        }
#endif
        if (CurrentInput & PAD_CROUCH)
            CurrentAction = ACTOR_ACTION_CROUCH_IDLE;
        else if (CurrentInput & PAD_UP)
            CurrentAction = ACTOR_ACTION_READY_DODGE_FORWARD;
        else if (CurrentInput & PAD_DOWN)
            CurrentAction = ACTOR_ACTION_READY_DODGE_BACKWARD;
        else if (CurrentInput & PAD_RIGHT)
            CurrentAction = ACTOR_ACTION_READY_DODGE_RIGHT;
        else if (CurrentInput & PAD_LEFT)
            CurrentAction = ACTOR_ACTION_READY_DODGE_LEFT;
        else
            return;
        CurrentActionSpeed = 1;
        return;
    case ACTOR_ACTION_READY_DODGE_FORWARD - ACTOR_ACTION_READY_BASE:
    case ACTOR_ACTION_READY_DODGE_BACKWARD - ACTOR_ACTION_READY_BASE:
        if ((CurrentInput & PAD_JUMP) && (~CurrentActor->pad.previous & PAD_JUMP))
            StartCurrentActorJump();
        /* Fall through even after a successful jump attempt. */
    case ACTOR_ACTION_READY_DODGE_RIGHT - ACTOR_ACTION_READY_BASE:
    case ACTOR_ACTION_READY_DODGE_LEFT - ACTOR_ACTION_READY_BASE:
        if (CurrentActorMotion->loop > 0)
        {
            if (CurrentInput & PAD_SPECIAL)
            {
                CurrentAction = ACTOR_ACTION_READY_GUARD;
                CurrentActionSpeed = 1;
            }
            else
                RecoverCurrentActor();
        }
        if (CurrentActorMotion->count == 1)
        {
            if (CurrentWaterDepth != WATER_NONE)
            {
                SpawnCurrentActorSplash(ACTOR_SPLASH_MOVE_RIPPLE);
                SpawnCurrentActorSplash(ACTOR_SPLASH_FOOTSTEP);
            }
            else
            {
                SpawnMovementTrail(CurrentActorPosition, CurrentActorVelocity, MOVEMENT_TRAIL_DUST);
                PlayActorVoice(CurrentActor, ACTOR_SOUND_MOVEMENT_START);
            }
        }
        if (((short)CurrentInput & PAD_ATTACK) &&
            (~CurrentActor->pad.previous & PAD_ATTACK) && (CurrentActor->flags & ACTOR_WEAPON_DRAWN))
        {
            StartCurrentActorAttack();
        }
        return;
    case ACTOR_ACTION_READY_DRAG_BODY - ACTOR_ACTION_READY_BASE:
        if (CurrentActorMotion->count < 0)
            return;
        if (CurrentInput & (PAD_UP | PAD_HORIZONTAL))
        {
            if (CurrentActorMotion->loop < 0)
                CurrentActorMotion->loop = 0;
            if (CurrentInput & PAD_UP)
            {
                if (CurrentInput & PAD_HORIZONTAL)
                {
                    SVECTOR *rotation = CurrentActorRotation;
                    int turn = CurrentActor->turn / 2;
                    int yaw = rotation->vy;

                    rotation->vy = yaw + turn * (CurrentInput & PAD_RIGHT ? 1 : -1);
                }
                UpdateActorVelocity(1);
            }
            else if (CurrentInput & PAD_HORIZONTAL)
            {
                SVECTOR *rotation = CurrentActorRotation;
                int turn = CurrentActor->turn;
                int yaw = rotation->vy;

                rotation->vy = yaw + turn * (CurrentInput & PAD_RIGHT ? 1 : -1);
                UpdateActorVelocity(1);
            }
        }
        else if (CurrentActorMotion->loop >= 0)
        {
            UpdateActorVelocity(-1);
            CurrentActorMotion->loop = MOTION_LOOP_STOPPED;
        }
        if ((CurrentInput & PAD_SPECIAL) && PlayerActor->target->motion.action == ACTOR_ACTION_DEATH_DRAGGED)
            return;
#if !TRIAL_ACTOR_CONTROLS
        if (!StoryState && CurrentMap == GAME_MAP_LABOR_SHORTAGE &&
            CurrentActorPosition->vx / 1000 == -16 &&
            CurrentActorPosition->vz / 1000 == 78)
        {
            short index;

            StoryState = 1;
            for (index = 0; index < 10; index++)
                DropHeldActorItem(PlayerActor->target, 0, 15);
            PlayActorSound(0, 1);
        }
#endif
#if TRIAL_ACTOR_CONTROLS
    recover:
        RecoverCurrentActor();
        return;
#else
        goto recover;
#endif
    }
    if (CurrentActor->terrain.height <= (short)CurrentActor->height + 300 &&
        (unsigned short)CurrentActorMotion->action - (unsigned)ACTOR_ACTION_READY_FORWARD < 2 &&
        (!CurrentActorMotion->count || CurrentActorMotion->count == CurrentActorMotion->motion->time / 2))
    {
        code = CurrentActor->terrain.material & TERRAIN_CLASS_MASK;
#if !TRIAL_ACTOR_CONTROLS
        if (CurrentMap == GAME_MAP_SHADOW_PURSUIT || CurrentMap == GAME_MAP_TODA_WAR_CAMP)
        {
            if (!(rand() & 3))
                code = TERRAIN_WATER;
            else
                PlayActorVoice(CurrentActor, ACTOR_SOUND_WATER_STEP);
        }
#endif
        switch (code)
        {
        case TERRAIN_WATER:
            if (CurrentActor->terrain.height <= (short)CurrentActor->height)
            {
                SpawnCurrentActorSplash(ACTOR_SPLASH_FOOTSTEP);
                break;
            }
        case TERRAIN_EFFECT:
            if (CurrentActor == PlayerActor)
            {
                if (GetTerrainEffect(&CurrentActor->terrain) != 18)
                    goto footstep;
                SetActorAlertPosition(ACTOR_ALERT_FULL_DURATION, CurrentActorPosition);
                PlayActorSound(CurrentActorPosition, 3);
            }
            break;
        default:
        footstep:
            if (CurrentActor == PlayerActor)
                PlaySoundEffect(ACTOR_SOUND_FOOTSTEP_ALT, 42);
            else
                PlayActorVoice(CurrentActor, ACTOR_SOUND_FOOTSTEP_ALT);
            break;
        }
    }
    if (((short)CurrentInput & PAD_ATTACK) && (~CurrentActor->pad.previous & PAD_ATTACK))
    {
        StartCurrentActorAttack();
        return;
    }
    if (CurrentInput & PAD_SPECIAL)
    {
        if (CurrentActor->flags & ACTOR_WEAPON_DRAWN)
        {
            if (*(unsigned int *)CurrentActor->pad.history == ((PAD_SPECIAL << 16) | PAD_SPECIAL))
                CurrentAction = ACTOR_ACTION_SHEATHE_WEAPON;
            else
                CurrentAction = ACTOR_ACTION_READY_GUARD;
        }
        else
            CurrentAction = ACTOR_ACTION_READY_GUARD;
        CurrentActionSpeed = 1;
    }
    else if ((CurrentInput & PAD_ATTACK) && CurrentActorMotion->loop)
    {
        CurrentAction = ACTOR_ACTION_SHEATHE_WEAPON;
        CurrentActionSpeed = 1;
    }
    else if (CurrentInput & PAD_CROUCH)
    {
        CurrentAction = ACTOR_ACTION_CROUCH_IDLE;
        CurrentActionSpeed = 1;
    }
    else if ((CurrentInput & PAD_JUMP) && (~CurrentActor->pad.previous & PAD_JUMP))
        StartCurrentActorJump();
    else if (CurrentInput & PAD_USE_ITEM)
        StartCurrentActorItem();
    else if (CurrentInput & PAD_UP)
    {
        CurrentAction = ACTOR_ACTION_READY_FORWARD;
        CurrentActionSpeed = 1;
    }
    else if (CurrentInput & PAD_DOWN)
    {
        CurrentAction = ACTOR_ACTION_READY_BACKWARD;
        CurrentActionSpeed = 1;
    }
    if (CurrentAction == ACTOR_ACTION_SHEATHE_WEAPON &&
        (CurrentActor->kind == ACTOR_KIND_TATSUMARU
#if !TRIAL_ACTOR_CONTROLS
         || (CurrentActor->kind == ACTOR_KIND_RIKIMARU && CurrentSequence > SEQUENCE_RIKIMARU_FINAL_DAWN_EVENT)
#endif
        ))
    {
        CurrentAction = CurrentActorMotion->action;
        CurrentActionSpeed = 0;
    }
    if (!CurrentActorMotion->count && CurrentWaterDepth != WATER_NONE)
        SpawnCurrentActorSplash(ACTOR_SPLASH_RIPPLE);
}
