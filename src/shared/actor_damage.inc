#include "actor_ai.h"
#include "actor_damage.h"
#include "audio.h"
#include "map_model.h"
#include "save_state.h"

int abs(int value);
int rand(void);

/* These negative damage values force a defeat. The dart becomes a zero-damage
 * death reaction; melee restores the attack power for the remaining reactions. */
enum {
    DAMAGE_FATAL_MELEE = -2,
    DAMAGE_FATAL_POISON_DART = -1
};

void ControlCurrentActorDamage(void)
{
    short damage = 0;
    short blood_part = 0;
    short knockdown = 0;
    short hit, angle, speed, value;
    short object_type;
    Actor *attacker;
    VECTOR point;
    SVECTOR delta;

    if (CurrentAction >= ACTOR_ACTION_HURT_LAND_BACKWARD)
    {
        if (CurrentAction < ACTOR_ACTION_HURT_GET_UP)
            return;
        if (CurrentAction == ACTOR_ACTION_HURT_GET_UP && CurrentActor == PlayerActor)
            return;
    }
    if (CurrentActor->health <= 0 || CurrentActor->health == ACTOR_HEALTH_IGNORE_HITS)
        return;
    if (CurrentActor == PlayerActor)
    {
        if (CurrentActor->thinking.functions[0] == IgnoreActorInput)
            return;
        CurrentActor->target = 0;
        CameraMode = CAMERA_NORMAL;
        switch (CurrentAction)
        {
        case ACTOR_ACTION_USE_RESTORATIVE:
            if (CurrentActorMotion->count < CurrentActorMotion->motion->time * 2 / 3)
                DropHeldActorItem(CurrentActor, 0, CurrentActor->active_item);
        case ACTOR_ACTION_WATER_HIDE:
        case ACTOR_ACTION_BLOW_ITEM:
            HideHeldActorItem();
            break;
        }
    }
    CurrentActorMotion->mask = MOTION_MASK_ALL;
    CurrentActorRotation->vx = CurrentActorRotation->vz = 0;
    if (CurrentActor->flags & ACTOR_WEAPON_SWAP_ACTIVE)
    {
        switch (CurrentActor->kind)
        {
        case ACTOR_KIND_TATSUMARU:
            SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                   WEAPON_SWAP_RESTORE);
            break;
        case ACTOR_KIND_SHIUNSAI:
            SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                   WEAPON_SWAP_RESTORE);
            break;
        case 0xf5:
            SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                   WEAPON_SWAP_RESTORE);
            break;
        case ACTOR_KIND_MOTOHIDE:
            SwapCurrentActorWeapons(ACTOR_WEAPON_SECONDARY, ACTOR_WEAPON_SECONDARY_ALTERNATE,
                                   WEAPON_SWAP_RESTORE);
            break;
        }
    }
    SetActorWeaponContacts(CurrentActor, WEAPON_CONTACTS_STOP_TRAILS);

    if (ActorCollisions[CurrentActor->hit_collision].offset.flags & COLLISION_OBJECT)
    {
        if (CurrentActor->state == ACTOR_STATE_HURT && CurrentAction != ACTOR_ACTION_HURT_SLEEP &&
            CurrentActorMotion->count < 4)
            return;
        hit = ActorCollisions[CurrentActor->hit_collision].offset.flags & OBJECT_HIT_KIND_MASK;
        switch (hit)
        {
        case OBJECT_HIT_POISON_ARROW:
            CurrentActor->flags |= ACTOR_POISONED;
        case 33:
            knockdown = 1;
            if (CurrentActor != PlayerActor &&
                (CurrentActor->flags & (ACTOR_VISIBLE | ACTOR_WEAPON_DRAWN)) !=
                (ACTOR_VISIBLE | ACTOR_WEAPON_DRAWN))
                return;
        case OBJECT_HIT_ARROW:
            damage = 5;
            break;
        case 27:
            CurrentActor->flags |= ACTOR_POISONED;
        case 24:
            damage = 10;
            break;
        case OBJECT_HIT_BLADE:
            damage = 15;
            break;
        case OBJECT_HIT_GUNSHOT:
            damage = 20;
            break;
        case OBJECT_HIT_FIRE_ARROW:
            damage = 25;
            goto burn;
        case OBJECT_HIT_GRENADE:
            damage = 30;
        burn:
            /* High half: lifetime; low half: stagger between part pairs. */
            SpawnActorBurn(CurrentActor, (120 << 16) | 10);
            knockdown = 1;
            break;
        case OBJECT_HIT_MINE:
            damage = 35;
            SpawnActorBurn(CurrentActor, (120 << 16) | 10);
            knockdown = 1;
#if !TRIAL_ACTOR_CONTROLS
            if (CurrentMap == GAME_MAP_KANSEN_CAVERNS && CurrentActorPosition->vx / 1000 == -24 &&
                CurrentActorPosition->vz / 1000 == -29)
            {
                if (!StoryState)
                {
                    StoryState = 1;
                    for (value = 1; value < ITEM_INVENTORY_COUNT; value++)
                    {
                        CurrentActor->inventory[value] <<= 1;
                        PlayActorSound(0, 1);
                    }
                }
                else
                {
                    damage = 55;
                    for (value = 1; value < ITEM_INVENTORY_COUNT; value++)
                        CurrentActor->inventory[value] = 0;
                }
            }
#endif
            break;
        case OBJECT_HIT_CALTROPS:
            if (CurrentAction != ACTOR_ACTION_HURT_CALTROPS)
            {
                damage = 3;
                blood_part = -1;
            }
            else
                hit = -1;
            break;
        case OBJECT_HIT_POISON_DART:
            CurrentActor->flags |= ACTOR_POISONED;
            if (!IsActorStealthVulnerable(CurrentActor))
            {
                damage = 1;
                blood_part = -1;
            }
            else
                damage = DAMAGE_FATAL_POISON_DART;
            break;
        case OBJECT_HIT_POISON_CLOUD:
            hit = -1;
            CurrentAction = ACTOR_ACTION_HURT_IRRITANT;
            CurrentActionSpeed = 1;
            CurrentActor->flags |= ACTOR_POISONED;
            break;
        case OBJECT_HIT_SMOKE:
        case 25:
            hit = -1;
            CurrentAction = ACTOR_ACTION_HURT_IRRITANT;
            CurrentActionSpeed = 1;
            CurrentActor->flags |= ACTOR_BURNING;
            break;
        case OBJECT_HIT_SLEEP_GAS:
            if (CurrentAction == ACTOR_ACTION_SLEEP)
                return;
            hit = -1;
            CurrentAction = ACTOR_ACTION_HURT_SLEEP;
            CurrentActionSpeed = 1;
            CurrentActor->flags = (CurrentActor->flags & ~ACTOR_CONFUSED) | ACTOR_SLEEPING;
            break;
        case OBJECT_HIT_CONFUSION_POWDER:
            if (CurrentAction == ACTOR_ACTION_SLEEP)
                return;
            if (!(CurrentActor->flags & ACTOR_SLEEPING))
            {
                CurrentAction = ACTOR_ACTION_HURT_CONFUSION;
                CurrentActionSpeed = 1;
                CurrentActor->flags |= ACTOR_CONFUSED;
            }
            hit = -1;
            break;
        default:
            return;
        }
        if (damage == 0 && (CurrentActor->state == ACTOR_STATE_HURT ||
            (CurrentActor->state == ACTOR_STATE_WATER && CurrentActorMotion->action >= ACTOR_ACTION_WATER_SURFACE)))
        {
            CurrentAction = CurrentActorMotion->action;
            CurrentActionSpeed = 0;
            return;
        }
        RumbleActor(CurrentActor, 4, 1);
        if (hit == -1)
        {
            if ((CurrentActor->kind & ACTOR_KIND_GROUP_MASK) == ACTOR_KIND_GROUP_ANIMAL ||
                CurrentActor->kind == ACTOR_KIND_TIGER || CurrentActor->kind == ACTOR_KIND_NINJA_DOG)
            {
                CurrentAction = ACTOR_ACTION_HURT_FRONT;
                CurrentActionSpeed = 1;
            }
            ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed);
            PlayActorVoice(CurrentActor, rand() & 1 ? ACTOR_VOICE_HURT : ACTOR_VOICE_HURT_ALT);
            return;
        }
        NextModelCollision(&CurrentActor->model->parts[0], CurrentActor->hit_collision);
        attacker = ActorCollisions[CurrentActor->hit_collision].owner;
        if (!attacker)
            angle = GetDirection(CurrentCollisionDistance.vx, CurrentCollisionDistance.vz,
                                 CurrentActorRotation->vy);
        else
            angle = GetDirection(attacker->position->vx - CurrentActorPosition->vx,
                                 attacker->position->vz - CurrentActorPosition->vz,
                                 CurrentActorRotation->vy);
        CommitActorRootPosition();
        CurrentActorRotation->vy += CurrentActor->model->parts[0].rotation.vy;
        CurrentActor->flags &= ~ACTOR_BURNING;
        if (damage > 0 && CurrentActor->skill != 0)
            damage /= 2;
        value = 0;
        object_type = ActorCollisions[CurrentActor->hit_collision].offset.flags & OBJECT_HIT_KIND_MASK;
        if (object_type == OBJECT_HIT_BLADE &&
            CurrentActor->skill > 4 && rand() % 3 == 0 && abs(angle) < 768 &&
            !(CurrentActor->flags & ACTOR_AIRBORNE))
            value = 1;
        else if ((CurrentActor->kind == ACTOR_KIND_KAGAMI || CurrentActor->kind == 0xf5 ||
                  CurrentActor->kind == ACTOR_KIND_SUZAKU || CurrentActor->kind == ACTOR_KIND_MOTOSEI ||
                  (CurrentActor == PlayerActor && (SaveState->equipment_flags & SAVED_EQUIPMENT_ARMOR))) &&
                 CurrentActor->state == ACTOR_STATE_READY)
        {
            if (object_type == OBJECT_HIT_ARROW)
                value = 1;
            else if (object_type == OBJECT_HIT_FIRE_ARROW)
            {
                damage /= 2;
                knockdown = 0;
            }
        }
        if (value)
        {
            CurrentAction = ACTOR_ACTION_GUARD_RECOIL;
            CurrentActionSpeed = 0;
            if (ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed) >= 0)
            {
                PlayMotion(CurrentActorMotion, 0);
                CurrentActorMotion->loop = -(damage + 8);
                GetMoveSpeed(CurrentActorVelocity, -(damage * 5 / 2 + 80), 0,
                             CurrentActorRotation->vy += angle);
                SpawnHitSparks(&ActorCollisions[CurrentActor->hit_collision].position, HIT_SPARK_IMPACT);
                PlayActorVoice(CurrentActor, 3);
                return;
            }
        }
    }
    else
    {
        DamageFocusActor = CurrentActor;
        attacker = ActorCollisions[CurrentActor->hit_collision].owner;
#if TRIAL_ACTOR_CONTROLS
        if (CurrentActor->kind == ACTOR_KIND_KIKU && attacker == PlayerActor)
            return;
        /* Retail trial still subdivides delta after removing the terrain ray. */
#endif
        delta.vx = attacker->position->vx - CurrentActorPosition->vx;
        delta.vy = attacker->position->vy - CurrentActorPosition->vy;
        delta.vz = attacker->position->vz - CurrentActorPosition->vz;
        value = 1;
        while (abs(delta.vx) > 100 || abs(delta.vy) > 100 || abs(delta.vz) > 100)
        {
            value <<= 1;
            delta.vx >>= 1;
            delta.vy >>= 1;
            delta.vz >>= 1;
        }
        point = *CurrentActorPosition;
        point.vy -= (short)CurrentActor->height / 2;
#if !TRIAL_ACTOR_CONTROLS
        if (TraceTerrainRay(&point, &delta, value))
            return;
#endif
        ActorCollisions[CurrentActor->hit_collision].offset.flags |= COLLISION_DISABLED;
        CommitActorRootPosition();
        CurrentActorRotation->vy += CurrentActor->model->parts[0].rotation.vy;
        angle = GetDirection(attacker->position->vx - CurrentActorPosition->vx,
                             attacker->position->vz - CurrentActorPosition->vz,
                             CurrentActorRotation->vy);
        damage = AttackDefinitions[attacker->attack_index].power;
        if (damage > 0)
        {
            if (CurrentActor == PlayerActor && (SaveState->equipment_flags & SAVED_EQUIPMENT_ARMOR))
                damage /= 3;
            else if (GameDifficulty != GAME_DIFFICULTY_EASY)
                damage -= damage * (short)(CurrentActor->skill % 5) / 10;
        }
        if (attacker->state == ACTOR_STATE_ATTACK)
            attacker->motion.loop = ~(damage / 3);
        hit = CurrentActor->model->parts[0].rotation.pad;
        point.vx = ActorCollisions[hit].position.vx;
        point.vy = ActorCollisions[CurrentActor->hit_collision].position.vy;
        point.vz = ActorCollisions[hit].position.vz;
        value = CurrentAction == ACTOR_ACTION_GUARD_RECOIL ||
            CurrentAction == ACTOR_ACTION_READY_BACKWARD || CurrentAction == ACTOR_ACTION_WATER_WADE_BACKWARD;
        if (!value && (CurrentActor->flags & ACTOR_WEAPON_DRAWN) &&
            (CurrentAction == ACTOR_ACTION_READY_GUARD ||
             (CurrentActor != PlayerActor && (CurrentInput & PAD_DOWN)) ||
             (CurrentActor->skill > 4 && rand() % 5 == 0)))
            value = 1;
        if (CurrentActor != PlayerActor && (rand() & 3) == 0)
            value = 0;
#if !TRIAL_ACTOR_CONTROLS
        if (attacker == PlayerActor && attacker->health > 5 && (SaveState->game_flags & GAME_FLAG_POWER_ATTACK))
        {
            value = 0;
            attacker->health -= 5;
            damage = 1000;
            MissionStats->detections++;
        }
#endif
        if (value && abs(angle) < (CurrentActor == PlayerActor ? 1280 : 768))
        {
            CurrentAction = ACTOR_ACTION_GUARD_RECOIL;
            CurrentActionSpeed = 0;
            if (ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed) >= 0)
            {
                PlayMotion(CurrentActorMotion, 0);
                CurrentActorMotion->loop = -(damage + 8);
                GetMoveSpeed(CurrentActorVelocity, -(damage * 5 / 2 + 80), 0,
                             CurrentActorRotation->vy += angle);
                SpawnHitSparks(&point, HIT_SPARK_IMPACT);
                PlayActorVoice(CurrentActor, 3);
                RumbleActor(CurrentActor == PlayerActor ? CurrentActor : attacker, 2, 2);
                return;
            }
        }
        if (CurrentActor != PlayerActor && attacker != PlayerActor)
            damage /= 3;
        else if (attacker == PlayerActor && IsActorStealthVulnerable(CurrentActor))
            damage = DAMAGE_FATAL_MELEE;
#if TRIAL_ACTOR_CONTROLS
        if (CurrentActor->kind == ACTOR_KIND_KIKU)
            damage *= 3;
#else
        else if (attacker != PlayerActor && CurrentMap < GAME_MAP_THIEVES_VILLAGE)
            damage /= 2;
#endif
        point.vx = (point.vx + ActorCollisions[CurrentActor->hit_collision].position.vx) / 2;
        point.vy = (point.vy + ActorCollisions[CurrentActor->hit_collision].position.vy) / 2;
        point.vz = (point.vz + ActorCollisions[CurrentActor->hit_collision].position.vz) / 2;
        SpawnHitSparks(&point, HIT_SPARK_WEAPON);
        PlayActorVoice(attacker, damage < 20 ? 4 : 5);
        RumbleActor(CurrentActor == PlayerActor ? CurrentActor : attacker, 4, 1);
    }

    if (damage > 0)
        AlertActorDamage();
    CurrentActor->health -= damage;
    if (CurrentActor->health <= 0 || damage < 0)
    {
        CurrentActor->health = 0;
        if (damage < 0)
            damage = damage == DAMAGE_FATAL_POISON_DART ? 0 : AttackDefinitions[attacker->attack_index].power;
        RecordActorDefeat(CurrentActor, attacker);
    }
    if (knockdown || damage > 20 || CurrentAction == ACTOR_ACTION_SLEEP ||
        CurrentAction == ACTOR_ACTION_HURT_SLEEP ||
        CurrentActor->terrain.height > (short)CurrentActor->height)
    {
        if (!CurrentActor->health && CurrentActor->inventory[ITEM_RESURRECTION])
        {
            CurrentActor->inventory[ITEM_RESURRECTION]--;
            if (CurrentWaterDepth == WATER_NONE)
                ResurrectActor(CurrentActor, attacker);
            else
            {
                SpawnActorHealing(CurrentActor, HEALING_EFFECT_HEALTH);
                CurrentActor->health = CurrentActor->max_health;
            }
            return;
        }
        if (CurrentAction != ACTOR_ACTION_HURT_SLEEP)
            PlayActorVoice(CurrentActor, CurrentActor->health ? ACTOR_VOICE_HURT_ALT : ACTOR_VOICE_DEATH);
        if (abs(angle) < 1024)
        {
            CurrentAction = ACTOR_ACTION_HURT_LAUNCH_BACKWARD;
            CurrentActionSpeed = 0;
            GetMoveSpeed(CurrentActorVelocity, -100, 0, CurrentActorRotation->vy += angle);
        }
        else
        {
            CurrentAction = ACTOR_ACTION_HURT_LAUNCH_FORWARD;
            CurrentActionSpeed = 0;
            GetMoveSpeed(CurrentActorVelocity, 100, 0, CurrentActorRotation->vy += angle + 2048);
        }
        RumbleActor(CurrentActor, 3, 4);
    }
    else if (!CurrentActor->health)
    {
        if (!(ActorCollisions[CurrentActor->hit_collision].offset.flags & COLLISION_OBJECT))
            RumbleActor(CurrentActor == PlayerActor ? CurrentActor : attacker, 4, 2);
        if (CurrentActor->inventory[ITEM_RESURRECTION])
        {
            CurrentActor->inventory[ITEM_RESURRECTION]--;
            if (CurrentWaterDepth == WATER_NONE)
                ResurrectActor(CurrentActor, attacker);
            else
            {
                SpawnActorHealing(CurrentActor, HEALING_EFFECT_HEALTH);
                CurrentActor->health = CurrentActor->max_health;
            }
            return;
        }
        if (!damage)
        {
            CurrentAction = ACTOR_ACTION_DEATH_POISON_DART;
            CurrentActionSpeed = 1;
            PlayActorVoice(CurrentActor, ACTOR_VOICE_HURT);
        }
        else
        {
            CurrentAction = ACTOR_ACTION_DEATH_NORMAL;
            CurrentActionSpeed = 1;
            if (ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed) < 0)
            {
                CurrentAction = rand() % ACTOR_DEATH_VARIANT_COUNT + ACTOR_ACTION_DEATH_VARIANT_FIRST;
                CurrentActionSpeed = 1;
            }
            PlayActorVoice(CurrentActor, ACTOR_VOICE_DEATH);
        }
    }
    else
    {
        if (abs(angle) < 768)
        {
            CurrentAction = ACTOR_ACTION_HURT_FRONT;
            CurrentActionSpeed = 1;
            CurrentActorRotation->vy += angle;
        }
        else if (abs(angle) > 1792)
        {
            CurrentAction = ACTOR_ACTION_HURT_BACK;
            CurrentActionSpeed = 1;
            CurrentActorRotation->vy += angle + 2048;
        }
        else
        {
            CurrentAction = angle > 0 ? ACTOR_ACTION_HURT_RIGHT : ACTOR_ACTION_HURT_LEFT;
            CurrentActionSpeed = 1;
        }
        if (!(ActorCollisions[CurrentActor->hit_collision].offset.flags & COLLISION_OBJECT))
        {
            RumbleActor(CurrentActor, 4, 1);
            speed = damage * 5 / 2 + 80;
            CurrentActionSpeed = 0;
            switch (CurrentAction)
            {
            case ACTOR_ACTION_HURT_FRONT:
                GetMoveSpeed(CurrentActorVelocity, -speed, 0, CurrentActorRotation->vy);
                break;
            case ACTOR_ACTION_HURT_BACK:
                GetMoveSpeed(CurrentActorVelocity, speed, 0, CurrentActorRotation->vy);
                break;
            case ACTOR_ACTION_HURT_RIGHT:
                GetMoveSpeed(CurrentActorVelocity, 0, speed, CurrentActorRotation->vy);
                break;
            case ACTOR_ACTION_HURT_LEFT:
                GetMoveSpeed(CurrentActorVelocity, 0, -speed, CurrentActorRotation->vy);
                break;
            }
        }
        else if (hit == OBJECT_HIT_CALTROPS)
        {
            CurrentAction = ACTOR_ACTION_HURT_CALTROPS;
            CurrentActionSpeed = 1;
        }
        PlayActorVoice(CurrentActor, rand() & 1 ? ACTOR_VOICE_HURT : ACTOR_VOICE_HURT_ALT);
    }
    if (CurrentActor != PlayerActor)
    {
        ShowActorHealth(CurrentActor);
        StoryDamage += damage < 1 ? 1000 : damage * 10;
    }
    if (CurrentActor->state == ACTOR_STATE_WATER && CurrentActorMotion->action >= ACTOR_ACTION_WATER_SURFACE &&
        CurrentActorMotion->action != ACTOR_ACTION_WATER_CLIMB_OUT)
    {
        if (!CurrentActor->health)
            CurrentAction = ACTOR_ACTION_DEATH_DROWN;
        else if ((CurrentActor->terrain.material & TERRAIN_CLASS_MASK) == TERRAIN_SUBMERGED)
            CurrentAction = ACTOR_ACTION_HURT_UNDERWATER;
        else
            CurrentAction = ACTOR_ACTION_HURT_WATER_SURFACE;
        CurrentActionSpeed = 1;
    }
    if ((CurrentActor->kind & ACTOR_KIND_GROUP_MASK) == ACTOR_KIND_GROUP_ANIMAL ||
        CurrentActor->kind == ACTOR_KIND_TIGER ||
        CurrentActor->kind == ACTOR_KIND_NINJA_DOG || CurrentActor->kind == ACTOR_KIND_NOBLEWOMAN)
    {
        if (!CurrentActor->health && CurrentActor->kind == ACTOR_KIND_SHARK)
        {
            CurrentAction = ACTOR_ACTION_DEATH_ANIMAL_WATER;
            CurrentActionSpeed = 1;
        }
        else
        {
            CurrentAction = CurrentActor->health ? ACTOR_ACTION_HURT_FRONT : ACTOR_ACTION_DEATH_NORMAL;
            CurrentActionSpeed = 1;
        }
    }
    if (CurrentActor == PlayerActor && !CurrentActor->health
#if !TRIAL_ACTOR_CONTROLS
        && !MapStreamingBusy
#endif
       )
    {
        LoadXaArchive(DamageDeathMusicPath, MissionMusicTracks);
        PlayXaTrack(CurrentActor->kind * 2 + 14);
    }
#if !TRIAL_ACTOR_CONTROLS
    if (CurrentMap == GAME_MAP_LABOR_SHORTAGE)
        blood_part = -1;
#endif
    if (blood_part != -1)
    {
        SpawnHitBlood(GetModelWorldPoint(&CurrentActor->model->parts[blood_part].coord, 0),
                      CurrentActorRotation->vy + angle + 0x840);
        SpawnHitBlood(GetModelWorldPoint(&CurrentActor->model->parts[blood_part].coord, 0),
                      CurrentActorRotation->vy + angle + 0x7c0);
    }
    CurrentActorMotion->action = -1;
    ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed);
    return;
}
