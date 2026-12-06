#include "actor_ai.h"
#include "actor_damage.h"
#if TRIAL_ACTOR_CONTROLS
#include "trial_item.h"
#endif

int rand(void);

static inline void DampenHurtVelocity(void)
{
    /* Keep the four-unit steps even when they cross zero. */
    SVECTOR *velocity = CurrentActorVelocity;
    int value = velocity->vx;

    if (value != 0)
    {
        if (value > 0)
            value -= 4;
        else
            value += 4;
        velocity->vx = value;
    }
    velocity = CurrentActorVelocity;
    value = velocity->vz;
    if (value != 0)
    {
        if (value > 0)
            value -= 4;
        else
            value += 4;
        velocity->vz = value;
    }
}

static inline void TurnHurtActor(void)
{
    int turn = CurrentActor->turn / 2;
    SVECTOR *rotation;
    int yaw;
    short turned;

    rotation = CurrentActorRotation;
    yaw = rotation->vy;
    if (!(CurrentInput & PAD_RIGHT))
        turned = yaw - turn;
    else
        turned = yaw + turn;
    rotation->vy = turned;
    UpdateActorVelocity(1);
}

static inline void UpdateDownedActor(void)
{
    Actor *actor;
    short delay = 0;

    if ((CurrentActor->kind & ACTOR_KIND_GROUP_MASK) < 0xe0)
    {
        delay = (CurrentActor->flags & ACTOR_SLEEPING) ? -60 :
            -((CurrentActor->max_health - CurrentActor->health) / 2);
    }
    actor = CurrentActor;
    if (actor->health == 0)
    {
        if (actor == PlayerActor)
            HideHeldActorItem();
        EquipCurrentActorWeapon(WEAPON_REMOVE_CONTACTS);
        AlignCurrentActorToFloor();
        /* Death processing starts with the downed action still selected. */
        CurrentActor->state = ACTOR_STATE_DEATH;
        CurrentActorMotion->loop = 1;
        ControlCurrentActorDeath();
    }
    else
    {
        CurrentActorMotion->loop--;
        if (CurrentActorMotion->loop < delay)
        {
            CurrentAction = ACTOR_ACTION_HURT_GET_UP;
            CurrentActionSpeed = 1;
            actor->flags &= ~ACTOR_SLEEPING;
        }
    }
}

void ControlCurrentActorHurt(void)
{
    VECTOR splash, *point;

    if (CurrentActorMotion->count == 1 && CurrentActor == PlayerActor)
        HideHeldActorItem();
    switch ((short)(CurrentActorMotion->action - ACTOR_ACTION_HURT_BASE))
    {
    case ACTOR_ACTION_HURT_FRONT - ACTOR_ACTION_HURT_BASE:
    case ACTOR_ACTION_HURT_BACK - ACTOR_ACTION_HURT_BASE:
    case ACTOR_ACTION_HURT_RIGHT - ACTOR_ACTION_HURT_BASE:
    case ACTOR_ACTION_HURT_LEFT - ACTOR_ACTION_HURT_BASE:
        DampenHurtVelocity();
        if (CurrentInput & (PAD_LEFT | PAD_RIGHT))
            TurnHurtActor();
        break;
    case ACTOR_ACTION_HURT_IRRITANT - ACTOR_ACTION_HURT_BASE:
        if (CurrentActorMotion->count == 1)
        {
            PlayActorVoice(CurrentActor, ACTOR_VOICE_HURT);
            CurrentActor->flags &= ~ACTOR_BURNING;
        }
        break;
    case ACTOR_ACTION_HURT_POISON - ACTOR_ACTION_HURT_BASE:
        if (CurrentActorMotion->count == 1)
        {
            PlayActorVoice(CurrentActor, ACTOR_VOICE_HURT_ALT);
            SpawnHitBlood(GetModelWorldPoint(&CurrentActor->model->parts[2].coord, 0),
                CurrentActorRotation->vy);
        }
        break;
    case ACTOR_ACTION_HURT_SLEEP - ACTOR_ACTION_HURT_BASE:
        if (CurrentActorMotion->count == 1)
            PlayActorVoice(CurrentActor, ACTOR_VOICE_HURT);
        else if (CurrentActorMotion->loop > 0)
        {
            UpdateActorVelocity(-1);
            CurrentActorMotion->loop = MOTION_LOOP_STOPPED;
        }
        else if (CurrentActorMotion->loop < 0)
        {
            CurrentActorMotion->loop--;
            if (CurrentActorMotion->loop < -200)
            {
                CurrentAction = ACTOR_ACTION_HURT_WAKE;
                CurrentActionSpeed = 1;
                CurrentActor->flags &= ~ACTOR_SLEEPING;
            }
            return;
        }
        break;
    case ACTOR_ACTION_HURT_CONFUSION - ACTOR_ACTION_HURT_BASE:
        if (CurrentActorMotion->count == 1)
            PlayActorVoice(CurrentActor, rand() & 1 ? ACTOR_VOICE_HURT : ACTOR_VOICE_HURT_ALT);
        break;
    case ACTOR_ACTION_HURT_LAUNCH_BACKWARD - ACTOR_ACTION_HURT_BASE:
    case ACTOR_ACTION_HURT_LAUNCH_FORWARD - ACTOR_ACTION_HURT_BASE:
        if (CurrentActorMotion->count == 1)
        {
            GetMoveSpeed(CurrentActorVelocity,
                CurrentAction == ACTOR_ACTION_HURT_LAUNCH_BACKWARD ? -100 : 100,
                0, CurrentActorRotation->vy);
#if TRIAL_ACTOR_CONTROLS
            DropActorTrialItems(CurrentActor);
#endif
        }
        if (CurrentActorMotion->loop > 0)
        {
            if (CurrentActor->terrain.height > 20000)
            {
                CurrentAction = ACTOR_ACTION_FALL;
                CurrentActionSpeed = 0;
            }
            else
                CurrentActorMotion->loop = MOTION_LOOP_STOPPED;
        }
        else if (CurrentActorMotion->loop == 0)
            CurrentActorVelocity->vy =
                (CurrentActorMotion->count - (CurrentActorMotion->motion->time >> 1)) * 10;
        if ((CurrentActor->flags & ACTOR_FLOOR_CONTACT) ||
            CurrentActor->terrain.height < (short)CurrentActor->height)
        {
            CurrentAction = CurrentAction == ACTOR_ACTION_HURT_LAUNCH_BACKWARD ?
                ACTOR_ACTION_HURT_LAND_BACKWARD : ACTOR_ACTION_HURT_LAND_FORWARD;
            CurrentActionSpeed = 1;
            ChangeCurrentActorAction(CurrentAction, 1);
        }
        if (
#if !TRIAL_ACTOR_CONTROLS
            CurrentMap != GAME_MAP_LABOR_SHORTAGE &&
#endif
            (short)(CurrentActorMotion->count % 5) == 0 && rand() % 5 == 0)
        {
            point = GetModelWorldPoint(&CurrentActor->model->parts[0].coord, 0);
            SpawnHitBlood(point, rand());
        }
        return;
    case ACTOR_ACTION_HURT_LAND_BACKWARD - ACTOR_ACTION_HURT_BASE:
    case ACTOR_ACTION_HURT_LAND_FORWARD - ACTOR_ACTION_HURT_BASE:
        if (CurrentActorMotion->count == 1)
        {
            if (CurrentActor->health != 0)
                RumbleActor(CurrentActor, 2, 1);
            if (GameDifficulty == GAME_DIFFICULTY_HARD)
                AlertActorDamage();
            if ((CurrentActor->terrain.material & TERRAIN_CLASS_MASK) == TERRAIN_WATER)
            {
                SpawnWaterSplash(CurrentActorPosition, 0x800);
                PlayActorVoice(CurrentActor, ACTOR_SOUND_SPLASH);
            }
            else if ((CurrentActor->terrain.material & TERRAIN_CLASS_MASK) == TERRAIN_GROUND)
            {
                SpawnSmoke(CurrentActorPosition, SMOKE_DUST);
                PlayActorVoice(CurrentActor, ACTOR_SOUND_BODY_LAND);
            }
        }
        else if (CurrentActorMotion->loop > 0)
        {
            CurrentAction = ACTOR_ACTION_HURT_DOWNED;
            CurrentActionSpeed = 1;
        }
        return;
    case ACTOR_ACTION_HURT_DOWNED - ACTOR_ACTION_HURT_BASE:
        if (CurrentActorMotion->count >= 0)
            UpdateDownedActor();
        return;
    case ACTOR_ACTION_HURT_WATER_SURFACE - ACTOR_ACTION_HURT_BASE:
        if ((short)(CurrentActorMotion->count % 3) == 0 && (rand() & 1))
        {
            splash.vx = CurrentActorPosition->vx + rand() % 1000 - 500;
            splash.vz = CurrentActorPosition->vz + rand() % 1000 - 500;
            splash.vy = CurrentWaterSurface;
            SpawnWaterSplash(&splash, 0x200);
            if (rand() & 1)
                SpawnCurrentActorSplash(ACTOR_SPLASH_FOOTSTEP);
        }
        if (CurrentActorMotion->loop > 0)
        {
            CurrentAction = ACTOR_ACTION_WATER_SURFACE;
            CurrentActionSpeed = 1;
        }
        return;
    case ACTOR_ACTION_HURT_UNDERWATER - ACTOR_ACTION_HURT_BASE:
        if ((short)(CurrentActorMotion->count % 5) == 0 && (rand() & 1))
        {
            PlayActorVoice(CurrentActor, ACTOR_SOUND_UNDERWATER_BUBBLES);
            SpawnMovementTrail(CurrentActorPosition, CurrentActorVelocity, MOVEMENT_TRAIL_BUBBLES);
        }
        if (CurrentActorMotion->loop > 0)
        {
            CurrentAction = ACTOR_ACTION_UNDERWATER_IDLE;
            CurrentActionSpeed = 1;
        }
        return;
    }
    if (CurrentActorMotion->loop > 0)
        RecoverCurrentActor();
}
