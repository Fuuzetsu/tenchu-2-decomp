#include "actor_damage.h"
#include "item.h"

int rand(void);

void ControlCurrentActorTransitions(void)
{
    int value;
    VECTOR direction, *position;
    ItemObject *projectile;

    switch ((short)(CurrentActorMotion->action - ACTOR_ACTION_TRANSITION_BASE))
    {
    case ACTOR_ACTION_DRAW_WEAPON - ACTOR_ACTION_TRANSITION_BASE:
        if (!(CurrentActor->flags & ACTOR_WEAPON_DRAWN))
        {
            for (value = 0; WeaponMotionFrames[value].clip_id != -1; value++)
                if (WeaponMotionFrames[value].clip_id == CurrentActorMotion->motion->id)
                    break;
            if (WeaponMotionFrames[value].clip_id == -1)
                value = (short)(CurrentActorMotion->motion->time / 3);
            else
                value = WeaponMotionFrames[value].swap_frame;
            if (CurrentActorMotion->count == value)
            {
                EquipCurrentActorWeapon(WEAPON_DRAW);
                if (CurrentActor->weapon->model_name)
                    PlayActorVoice(CurrentActor, ACTOR_VOICE_DRAW_WEAPON);
            }
        }
        if (CurrentActorMotion->loop)
        {
            CurrentAction = ACTOR_ACTION_READY_IDLE;
            CurrentActionSpeed = 1;
        }
        break;
    case ACTOR_ACTION_SHEATHE_WEAPON - ACTOR_ACTION_TRANSITION_BASE:
        if (CurrentActor->flags & ACTOR_WEAPON_DRAWN)
        {
            for (value = 0; WeaponMotionFrames[value].clip_id != -1; value++)
                if (WeaponMotionFrames[value].clip_id == CurrentActorMotion->motion->id)
                    break;
            if (WeaponMotionFrames[value].clip_id == -1)
                value = (short)(CurrentActorMotion->motion->time / 3);
            else
                value = WeaponMotionFrames[value].swap_frame;
            if (CurrentActorMotion->count == value)
            {
                EquipCurrentActorWeapon(WEAPON_SHEATHE);
                if (CurrentActor->weapon->model_name)
                    PlayActorVoice(CurrentActor, ACTOR_VOICE_SHEATHE_WEAPON);
            }
        }
        if (CurrentActorMotion->loop)
        {
            CurrentAction = ACTOR_ACTION_NORMAL_IDLE;
            CurrentActionSpeed = 1;
        }
        break;
    case ACTOR_ACTION_FALL - ACTOR_ACTION_TRANSITION_BASE:
        CurrentActorVelocity->vx -= CurrentActorVelocity->vx >> 3;
        CurrentActorVelocity->vz -= CurrentActorVelocity->vz >> 3;
        if ((CurrentActor->flags & ACTOR_FLOOR_CONTACT) ||
            CurrentActor->terrain.height <= (short)CurrentActor->height)
        {
            CurrentAction = ACTOR_ACTION_LAND;
            CurrentActionSpeed = 0;
            value = 1;
            switch (CurrentActor->kind & 0xf0)
            {
            case 0:
            case 0x40:
            case 0x50:
                if (!CurrentActorMotion->loop)
                    value = 0;
                break;
            case 0xe0:
            case 0xf0:
                value = 0;
                break;
            }
            if (!CurrentActor->health || (value && CurrentActor->last_vertical_velocity >= 400))
            {
                AlignCurrentActorToFloor();
                if (!CurrentActor->health ||
                    (CurrentActor->last_vertical_velocity >= 100 && GameDifficulty != GAME_DIFFICULTY_EASY))
                {
                    if (GameDifficulty == GAME_DIFFICULTY_HARD
#if TRIAL_ACTOR_CONTROLS
                        || CurrentActor->kind == ACTOR_KIND_KIKU
#endif
                    )
                    {
                        CurrentActor->health -= 10;
                        if (CurrentActor->health < 0)
                            CurrentActor->health = 0;
                        if (CurrentActor != PlayerActor)
                            ShowActorHealth(CurrentActor);
                    }
                    if (!CurrentActor->health &&
                        (CurrentActor->kind & ACTOR_KIND_GROUP_MASK) == ACTOR_KIND_GROUP_ANIMAL)
                        CurrentAction = ACTOR_ACTION_DEATH_NORMAL;
                    else
                        CurrentAction = (rand() & 1) ? ACTOR_ACTION_HURT_LAND_BACKWARD : ACTOR_ACTION_HURT_LAND_FORWARD;
                    CurrentActionSpeed = 1;
                    ChangeCurrentActorAction(CurrentAction, 1);
                    CurrentActorMotion->count = -5;
                }
            }
        }
        else if ((short)CurrentInput & PAD_ATTACK)
            StartCurrentActorAttack();
        break;
    case ACTOR_ACTION_LAND - ACTOR_ACTION_TRANSITION_BASE:
        if ((value = CurrentActor->terrain.blocked))
        {
            CurrentActorPosition->vx += TerrainEscapeDirections[value][0] * 100;
            CurrentActorPosition->vz += TerrainEscapeDirections[value][1] * 100;
            CurrentActorVelocity->vy = 0;
            CurrentActorVelocity->vx = 0;
        }
        CurrentActorVelocity->vx -= CurrentActorVelocity->vx >> 2;
        CurrentActorVelocity->vz -= CurrentActorVelocity->vz >> 2;
        if (CurrentActorMotion->count == 1)
        {
            CurrentActorMotion->mask = MOTION_MASK_ALL;
            CurrentActorRotation->vz = 0;
            CurrentActorRotation->vx = 0;
            RumbleActor(CurrentActor, 2, 1);
            if (CurrentWaterDepth != WATER_NONE)
                SpawnCurrentActorSplash(ACTOR_SPLASH_LARGE);
            else if (CurrentActorMotion->count == 1)
            {
                SpawnSmoke(CurrentActorPosition, SMOKE_DUST);
                PlayActorVoice(CurrentActor, ACTOR_SOUND_LAND);
            }
        }
        else if (CurrentActorMotion->loop > 0)
        {
            RecoverCurrentActor();
            if (CurrentActor == CameraActor && CameraMode == CAMERA_WAIT_RECOVERY)
                CameraMode = CAMERA_NORMAL;
        }
        if ((CurrentInput & PAD_CROUCH) && ((CurrentInput & PAD_JUMP) &&
            (~CurrentActor->pad.previous & PAD_JUMP)))
        {
            CurrentAction = ACTOR_ACTION_CROUCH_TURN;
            CurrentActionSpeed = 1;
        }
        break;
    case ACTOR_ACTION_SLEEP - ACTOR_ACTION_TRANSITION_BASE:
        if (CurrentActorMotion->loop > 0)
        {
            UpdateActorVelocity(-1);
            CurrentActorMotion->loop = MOTION_LOOP_STOPPED;
        }
        else if (CurrentInput)
        {
            CurrentAction = ACTOR_ACTION_HURT_GET_UP;
            CurrentActionSpeed = 1;
            ChangeCurrentActorAction(CurrentAction, 1);
            CurrentActorMotion->count = -10;
        }
        break;
    case ACTOR_ACTION_TAUNT - ACTOR_ACTION_TRANSITION_BASE:
        if (CurrentActorMotion->motion->id == ACTOR_CLIP_GARAN_TAUNT &&
            CurrentActorMotion->count == 20)
        {
            position = GetModelWorldPoint(
                &CurrentActor->model->parts[CurrentActor->weapon->part].coord,
                (SVECTOR *)CurrentActor->weapon->center);
            GetMoveVector(&direction, 1, 0, CurrentActorRotation->vy);
            direction.vy = 0;
            direction.vx >>= 10;
            direction.vz >>= 10;
            projectile = SpawnSpitProjectile(position, &direction);
            ActorCollisions[projectile->part.rotation.pad].owner = CurrentActor;
        }
        /* fall through */
    case ACTOR_ACTION_IDLE_GESTURE - ACTOR_ACTION_TRANSITION_BASE:
    case ACTOR_ACTION_SUSPICIOUS_NOTICE - ACTOR_ACTION_TRANSITION_BASE:
    case ACTOR_ACTION_COMBAT_ALERT - ACTOR_ACTION_TRANSITION_BASE:
        if (CurrentActorMotion->count == 1)
        {
            switch (CurrentAction)
            {
            case ACTOR_ACTION_TAUNT:
                value = PlayerActor->health ? ACTOR_VOICE_TAUNT :
                    ((rand() & 1) ? ACTOR_VOICE_EXERTION : ACTOR_VOICE_EXERTION_ALT);
                break;
            case ACTOR_ACTION_IDLE_GESTURE:
                value = ACTOR_VOICE_IDLE_GESTURE;
                break;
            case ACTOR_ACTION_COMBAT_ALERT:
                value = ACTOR_VOICE_ALERT;
                break;
            default:
                value = -1;
                break;
            }
            if (value != -1)
                PlayActorVoice(CurrentActor, (short)value);
        }
        else if (CurrentActorMotion->loop > 0)
        {
            if (CurrentAction == ACTOR_ACTION_COMBAT_ALERT)
            {
                CurrentAction = ACTOR_ACTION_DRAW_WEAPON;
                CurrentActionSpeed = 1;
            }
            else
                RecoverCurrentActor();
        }
        break;
    case 10:
    case ACTOR_ACTION_QUADRUPED_RICE_PICKUP - ACTOR_ACTION_TRANSITION_BASE:
        if (CurrentActorMotion->count == 1)
            UpdateActorVelocity(-1);
        else if (CurrentActorMotion->loop > 0)
            RecoverCurrentActor();
        break;
    }
}
