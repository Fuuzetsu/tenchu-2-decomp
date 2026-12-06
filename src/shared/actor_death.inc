#include "actor_damage.h"
#if TRIAL_ACTOR_CONTROLS
#include "trial_item.h"
#endif

int abs(int value);
int rand(void);

#if !TRIAL_ACTOR_CONTROLS
static inline void TryCorpseBloodPool(void)
{
    if (CurrentAction >= ACTOR_ACTION_DEATH_SPECIAL_BASE)
        return;
    if (CurrentAction <= ACTOR_ACTION_DEATH_NORMAL)
        return;
    if (CurrentMap != GAME_MAP_LABOR_SHORTAGE && CurrentMap != GAME_MAP_TRAINING_VILLAGE)
        SpawnCorpseBloodPool(CurrentActor);
}

#endif

void ControlCurrentActorDeath(void)
{
    VECTOR splash, *point;
    SVECTOR offset;
    ModelInstance *model = CurrentActor->model;
    SVECTOR *rotation;
    MotionKey *key;
    Actor *saved;
    int i, value, mask;

    if (CurrentAction == ACTOR_ACTION_DEATH_DRAGGED)
    {
        int width;

        point = GetModelWorldPoint(&PlayerActor->model->parts[5].coord, 0);
        width = (short)CurrentActor->width;
        GetMoveSpeed(&offset, -(width / 2), 0, PlayerActor->rotation->vy);
        point->vx += offset.vx;
        point->vz += offset.vz;
        if (PlayerActor->velocity.vx || PlayerActor->velocity.vz)
        {
            i = GetDirection(point->vx - CurrentActorPosition->vx,
                point->vz - CurrentActorPosition->vz, CurrentActorRotation->vy);
            value = PlayerActor->turn;

            if (abs(i) > value)
            {
                SVECTOR *carried_rotation = CurrentActorRotation;
                int yaw, turned;

                yaw = carried_rotation->vy;
                if (i <= 0)
                    turned = yaw - value;
                else
                    turned = yaw + value;
                carried_rotation->vy = turned;
            }
            CurrentActorPosition->vx = point->vx;
            CurrentActorPosition->vz = point->vz;
            if (CurrentActorMotion->loop < 0)
                CurrentActorMotion->loop = 0;
        }
        else if (CurrentActorMotion->loop >= 0)
            CurrentActorMotion->loop = MOTION_LOOP_STOPPED;
        if (PlayerActor->motion.action == ACTOR_ACTION_READY_DRAG_BODY && PlayerActor->target == CurrentActor &&
            abs(PlayerActor->position->vy - CurrentActorPosition->vy) <= 500 &&
            PlayerActor->target->terrain.blocked == 0)
            return;
        CurrentActorRotation->vy = (CurrentActorRotation->vy + 2048) % 4096;
        CurrentAction = ACTOR_ACTION_HURT_DOWNED;
        CurrentActionSpeed = 1;
        ChangeCurrentActorAction(ACTOR_ACTION_HURT_DOWNED, 1);
        CurrentActorMotion->count = -10;
        UpdateActorVelocity(-1);
        AlignCurrentActorToFloor();
        key = CurrentActorMotion->motion->rotation[0];
        rotation = &model->parts[0].rotation;
        setVector(rotation, key->x, key->y, key->z);
        ActorCollisions[model->parts[0].rotation.pad].offset.flags &= ~COLLISION_DISABLED;
        CurrentActor->flags &= ~ACTOR_ALERT_MARKER;
        return;
    }
    if (CurrentActorMotion->loop == MOTION_LOOP_CORPSE)
    {
        if (CurrentAction == ACTOR_ACTION_DEATH_DROWN ||
            CurrentAction == ACTOR_ACTION_DEATH_ANIMAL_WATER)
        {
            if (CurrentWaterDepth == WATER_SUBMERGED)
            {
                CurrentActorPosition->vy -= 10;
                CurrentActorVelocity->vy = 0;
            }
            else if (GameTick % 10 == 0 && rand() % 3 == 0)
                SpawnCurrentActorSplash(ACTOR_SPLASH_RIPPLE);
        }
        else if (PlayerActor->motion.action == ACTOR_ACTION_READY_DRAG_BODY && PlayerActor->target == CurrentActor)
        {
            CurrentAction = ACTOR_ACTION_DEATH_DRAGGED;
            CurrentActionSpeed = -1;
            CurrentActorRotation->vx = 0;
            CurrentActorRotation->vy = PlayerActor->rotation->vy;
            ChangeCurrentActorAction(ACTOR_ACTION_DEATH_DRAGGED, -1);
            CurrentActorMotion->count = 0;
            ActorCollisions[model->parts[0].rotation.pad].offset.flags |= COLLISION_DISABLED;
        }
        return;
    }
    switch ((short)(CurrentActorMotion->action - ACTOR_ACTION_DEATH_SPECIAL_BASE))
    {
    case ACTOR_ACTION_DEATH_POISON - ACTOR_ACTION_DEATH_SPECIAL_BASE:
        if (CurrentActorMotion->count == 1)
            SpawnHitBlood(GetModelWorldPoint(&CurrentActor->model->parts[2].coord, 0),
                CurrentActorRotation->vy);
        break;
    case ACTOR_ACTION_DEATH_POISON_DART - ACTOR_ACTION_DEATH_SPECIAL_BASE:
        if (CurrentActorMotion->count == 68)
            PlayActorVoice(CurrentActor, ACTOR_SOUND_BODY_LAND);
        break;
    case ACTOR_ACTION_DEATH_DROWN - ACTOR_ACTION_DEATH_SPECIAL_BASE:
        for (mask = i = 0; i < 4; i++)
        {
            value = GetTerrainHeight(CurrentActorPosition->vx + CorpseProbeCorners[i][0] * 500,
                CurrentWaterSurface - 500, CurrentActorPosition->vz + CorpseProbeCorners[i][1] * 500,
                TERRAIN_HEIGHT_UNCACHED);
            if (TerrainCurrentNode &&
            (TerrainCurrentNode->material & TERRAIN_CLASS_MASK) != TERRAIN_WATER &&
                (TerrainCurrentNode->material & TERRAIN_CLASS_MASK) != TERRAIN_SUBMERGED)
                value = TERRAIN_MISSING;
            if (value < CurrentActorPosition->vy || value == TERRAIN_MISSING)
                mask |= 1 << i;
        }
        CurrentActorPosition->vx += TerrainEscapeDirections[mask][0] * 500;
        CurrentActorPosition->vz += TerrainEscapeDirections[mask][1] * 500;
        /* Fall through to drowning playback after the shoreline probes. */
    case ACTOR_ACTION_DEATH_ANIMAL_WATER - ACTOR_ACTION_DEATH_SPECIAL_BASE:
        CurrentActorVelocity->vy = 0;
        i = CurrentActor->turn / 2;
        if (CurrentActorRotation->vx > i)
            CurrentActorRotation->vx -= i;
        else if (CurrentActorRotation->vx < -i)
            CurrentActorRotation->vx += i;
        if (CurrentWaterDepth == WATER_SUBMERGED)
        {
            CurrentActorPosition->vy -= 50;
            if ((short)(CurrentActorMotion->count % 5) == 0 && (rand() & 1))
            {
                PlayActorVoice(CurrentActor, ACTOR_SOUND_UNDERWATER_BUBBLES);
                SpawnMovementTrail(CurrentActorPosition, CurrentActorVelocity, MOVEMENT_TRAIL_BUBBLES);
            }
        }
        else if ((short)(CurrentActorMotion->count % 3) == 0 && (rand() & 1))
        {
            splash.vx = CurrentActorPosition->vx + rand() % 1000 - 500;
            splash.vz = CurrentActorPosition->vz + rand() % 1000 - 500;
            splash.vy = CurrentWaterSurface;
            SpawnWaterSplash(&splash, 0x200);
            if (rand() & 1)
                SpawnCurrentActorSplash(ACTOR_SPLASH_MOVE_RIPPLE);
        }
        break;
    case ACTOR_ACTION_DEATH_STEALTH_FRONT - ACTOR_ACTION_DEATH_SPECIAL_BASE:
    case ACTOR_ACTION_DEATH_STEALTH_BACK - ACTOR_ACTION_DEATH_SPECIAL_BASE:
    case ACTOR_ACTION_DEATH_STEALTH_RIGHT - ACTOR_ACTION_DEATH_SPECIAL_BASE:
    case ACTOR_ACTION_DEATH_STEALTH_LEFT - ACTOR_ACTION_DEATH_SPECIAL_BASE:
    case ACTOR_ACTION_DEATH_STEALTH_FALLING - ACTOR_ACTION_DEATH_SPECIAL_BASE:
    case ACTOR_ACTION_DEATH_STEALTH_CROUCHING - ACTOR_ACTION_DEATH_SPECIAL_BASE:
    case ACTOR_ACTION_DEATH_STEALTH_DRAWING - ACTOR_ACTION_DEATH_SPECIAL_BASE:
        if (!PlayerActor->target ||
            (CurrentActorPosition->vy != PlayerActor->position->vy &&
             CurrentActorMotion->action != ACTOR_ACTION_DEATH_STEALTH_FALLING) ||
            (CurrentActor->flags & ACTOR_STEALTH_CONTACT_MASK))
        {
            CurrentActor->target = 0;
            CurrentAction = ACTOR_ACTION_DEATH_VARIANT_FIRST + rand() % ACTOR_DEATH_VARIANT_COUNT;
            CurrentActionSpeed = 1;
            CurrentActorMotion->mask = MOTION_MASK_ALL;
            PlayActorVoice(CurrentActor, (rand() & 1) + ACTOR_VOICE_HURT);
            RumbleActor(PlayerActor, 4, 2);
            return;
        }
        if (CurrentActorMotion->loop > 0)
        {
            SetActorCollision(CurrentActor, 1);
            UpdateActorVelocity(-1);
            DamageFocusActor = 0;
            CurrentActorMotion->loop = MOTION_LOOP_CORPSE;
            CurrentActorMotion->mask = MOTION_MASK_ALL;
#if TRIAL_ACTOR_CONTROLS
            DropActorTrialItems(CurrentActor);
#endif
            return;
        }
        /* Consume one event at an exact frame; skipped frames do not catch up. */
        if (CurrentStealthEvent->frame == CurrentActorMotion->count)
        {
            switch (CurrentStealthEvent->effect)
            {
            case STEALTH_EFFECT_VICTIM_VOICE:
                PlayActorVoice(CurrentActor, CurrentStealthEvent->parameter);
                break;
            case STEALTH_EFFECT_BLOOD:
                PlayActorVoice(CurrentActor, ACTOR_SOUND_BLOOD);
                i = CurrentActorRotation->vy +
                    (CurrentStealthEvent->parameter >> STEALTH_BLOOD_TURN_SHIFT) * 1024;
                SpawnHitBlood(GetModelWorldPoint(
                    &CurrentActor->model->parts[CurrentStealthEvent->parameter & STEALTH_BLOOD_PART_MASK].coord, 0), i);
                break;
            case STEALTH_EFFECT_ATTACKER_CUE:
                if (CurrentStealthEvent->parameter >= STEALTH_ATTACKER_ABSOLUTE_CUE_MIN)
                {
                    PlayActorSound(0, CurrentStealthEvent->parameter);
                    switch (CurrentStealthEvent->parameter)
                    {
                    case 13:
                        RumbleActor(PlayerActor, 3, 2);
                        break;
                    case 12:
                    case 14:
                        RumbleActor(PlayerActor, 4, 1);
                        break;
                    case 15:
                        RumbleActor(PlayerActor, 2, 3);
                        break;
                    }
                }
                else
                    PlayActorVoice(PlayerActor, CurrentStealthEvent->parameter);
                break;
            case STEALTH_EFFECT_CONTROL:
                switch (CurrentStealthEvent->parameter & STEALTH_CONTROL_MASK)
                {
                case STEALTH_HOLD_WEAPON:
                    saved = CurrentActor;
                    CurrentActor = PlayerActor;
                    SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                           WEAPON_SWAP_APPLY);
                    CurrentActor = saved;
                    break;
                case STEALTH_RELEASE_WEAPON:
                    saved = CurrentActor;
                    CurrentActor = PlayerActor;
                    SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                           WEAPON_SWAP_RESTORE);
                    CurrentActor = saved;
                    break;
                case STEALTH_FREEZE_ROOT:
                    UpdateActorVelocity(-1);
                    CurrentActorMotion->mask = MOTION_MASK_NO_ROOT;
                    break;
                case STEALTH_FINISH:
                    CurrentActorMotion->loop = 1;
                    break;
                case STEALTH_FOCUS_VICTIM:
                    DamageFocusActor = CurrentActor;
                    break;
                }
                break;
            }
            CurrentStealthEvent++;
        }
        break;
    default:
#if !TRIAL_ACTOR_CONTROLS
        if (CurrentMap != GAME_MAP_LABOR_SHORTAGE)
        {
#endif
            if (CurrentActorMotion->count == 1)
            {
                switch (CurrentActor->kind & ACTOR_KIND_GROUP_MASK)
                {
                case 0:
                case 0x10:
                case ACTOR_KIND_GROUP_CIVILIAN:
                case ACTOR_KIND_GROUP_ANIMAL:
                case 0xe0:
                case 0xf0:
                    break;
                default:
                    /* The unused result still advances the shared RNG. */
                    rand();
                    break;
                }
            }
#if !TRIAL_ACTOR_CONTROLS
            if (CurrentMap != GAME_MAP_TRAINING_VILLAGE &&
                (short)(CurrentActorMotion->count % 5) == 0 && rand() % 5 == 0)
            {
                VECTOR *blood = GetModelWorldPoint(&CurrentActor->model->parts[0].coord, 0);

                SpawnHitBlood(blood, rand());
            }
        }
#endif
        break;
    }
    if ((unsigned int)((unsigned short)CurrentActorMotion->action - ACTOR_ACTION_DEATH_STEALTH_FRONT) > 6)
    {
        if (CurrentActorMotion->count == 1)
        {
            if (CurrentActor == PlayerActor)
                HideHeldActorItem();
            EquipCurrentActorWeapon(WEAPON_REMOVE_CONTACTS);
        }
        else if (CurrentActorMotion->loop > 0)
        {
#if !TRIAL_ACTOR_CONTROLS
            TryCorpseBloodPool();
#endif
            SetModelPartCollision(&model->parts[1], 0);
            SetActorCollision(CurrentActor, 1);
            (&ActorCollisions[model->parts[0].rotation.pad].size)->vy =
                CurrentActor->height = (short)CurrentActor->height / 8;
            (&ActorCollisions[model->parts[0].rotation.pad].size)->vx =
                (&ActorCollisions[model->parts[0].rotation.pad].size)->vz =
                CurrentActor->width = (short)CurrentActor->width / 2;
            SetActorWeaponContacts(CurrentActor, WEAPON_CONTACTS_STOP_TRAILS);
            UpdateActorVelocity(-1);
            AlignCurrentActorToFloor();
            DamageFocusActor = 0;
            CurrentActorMotion->loop = MOTION_LOOP_CORPSE;
#if TRIAL_ACTOR_CONTROLS
            DropActorTrialItems(CurrentActor);
#endif
        }
    }
}
