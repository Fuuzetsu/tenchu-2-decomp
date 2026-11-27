#include "actor_ai.h"
#include "actor_damage.h"
#if TRIAL_ACTOR_CONTROLS
#include "trial_item.h"
#endif

int rand(void);

static inline void DampenHurtVelocity(void)
{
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

    if ((CurrentActor->kind & 0xf0) < 0xe0)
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
        CurrentActor->state = ACTOR_STATE_DEATH;
        CurrentActorMotion->loop = 1;
        ControlCurrentActorDeath();
    }
    else
    {
        CurrentActorMotion->loop--;
        if (CurrentActorMotion->loop < delay)
        {
            CurrentAction = 0xa26;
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
    switch ((short)(CurrentActorMotion->action - 0xa00))
    {
    case 0:
    case 1:
    case 2:
    case 3:
        DampenHurtVelocity();
        if (CurrentInput & (PAD_LEFT | PAD_RIGHT))
            TurnHurtActor();
        break;
    case 0x10:
        if (CurrentActorMotion->count == 1)
        {
            PlayActorVoice(CurrentActor, 13);
            CurrentActor->flags &= ~ACTOR_BURNING;
        }
        break;
    case 0x11:
        if (CurrentActorMotion->count == 1)
        {
            PlayActorVoice(CurrentActor, 14);
            SpawnHitBlood(GetModelWorldPoint(&CurrentActor->model->parts[2].coord, 0),
                CurrentActorRotation->vy);
        }
        break;
    case 0x13:
        if (CurrentActorMotion->count == 1)
            PlayActorVoice(CurrentActor, 13);
        else if (CurrentActorMotion->loop > 0)
        {
            UpdateActorVelocity(-1);
            CurrentActorMotion->loop = -1;
        }
        else if (CurrentActorMotion->loop < 0)
        {
            CurrentActorMotion->loop--;
            if (CurrentActorMotion->loop < -200)
            {
                CurrentAction = 0xa14;
                CurrentActionSpeed = 1;
                CurrentActor->flags &= ~ACTOR_SLEEPING;
            }
            return;
        }
        break;
    case 0x15:
        if (CurrentActorMotion->count == 1)
            PlayActorVoice(CurrentActor, rand() & 1 ? 13 : 14);
        break;
    case 0x21:
    case 0x22:
        if (CurrentActorMotion->count == 1)
        {
            GetMoveSpeed(CurrentActorVelocity, CurrentAction == 0xa21 ? -100 : 100,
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
                CurrentActorMotion->loop = -1;
        }
        else if (CurrentActorMotion->loop == 0)
            CurrentActorVelocity->vy =
                (CurrentActorMotion->count - (CurrentActorMotion->motion->time >> 1)) * 10;
        if ((CurrentActor->flags & ACTOR_FLOOR_CONTACT) ||
            CurrentActor->terrain.height < (short)CurrentActor->height)
        {
            CurrentAction = CurrentAction == 0xa21 ? 0xa23 : 0xa24;
            CurrentActionSpeed = 1;
            ChangeCurrentActorAction(CurrentAction, 1);
        }
        if (
#if !TRIAL_ACTOR_CONTROLS
            CurrentMap != 12 &&
#endif
            (short)(CurrentActorMotion->count % 5) == 0 && rand() % 5 == 0)
        {
            point = GetModelWorldPoint(&CurrentActor->model->parts[0].coord, 0);
            SpawnHitBlood(point, rand());
        }
        return;
    case 0x23:
    case 0x24:
        if (CurrentActorMotion->count == 1)
        {
            if (CurrentActor->health != 0)
                RumbleActor(CurrentActor, 2, 1);
            if (GameDifficulty == 1)
                AlertActorDamage();
            if ((CurrentActor->terrain.material & TERRAIN_CLASS_MASK) == TERRAIN_WATER)
            {
                SpawnWaterSplash(CurrentActorPosition, 0x800);
                PlayActorVoice(CurrentActor, 28);
            }
            else if ((CurrentActor->terrain.material & TERRAIN_CLASS_MASK) == TERRAIN_GROUND)
            {
                SpawnSmoke(CurrentActorPosition, SMOKE_DUST);
                PlayActorVoice(CurrentActor, 24);
            }
        }
        else if (CurrentActorMotion->loop > 0)
        {
            CurrentAction = 0xa25;
            CurrentActionSpeed = 1;
        }
        return;
    case 0x25:
        if (CurrentActorMotion->count >= 0)
            UpdateDownedActor();
        return;
    case 0x16:
        if ((short)(CurrentActorMotion->count % 3) == 0 && (rand() & 1))
        {
            splash.vx = CurrentActorPosition->vx + rand() % 1000 - 500;
            splash.vz = CurrentActorPosition->vz + rand() % 1000 - 500;
            splash.vy = CurrentWaterSurface;
            SpawnWaterSplash(&splash, 0x200);
            if (rand() & 1)
                SpawnCurrentActorSplash(4);
        }
        if (CurrentActorMotion->loop > 0)
        {
            CurrentAction = ACTOR_ACTION_WATER_SURFACE;
            CurrentActionSpeed = 1;
        }
        return;
    case 4:
        if ((short)(CurrentActorMotion->count % 5) == 0 && (rand() & 1))
        {
            PlayActorVoice(CurrentActor, 27);
            SpawnMovementTrail(CurrentActorPosition, CurrentActorVelocity, 2);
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
