#include "actor_ai.h"
#include "actor_damage.h"
#include "item.h"

int abs(int value);
int rand(void);

enum { ATTACK_COMBO_WINDOW = 4, ATTACK_CLASH_PAUSE = 5 };

void ControlCurrentActorAttack(void)
{
    VECTOR direction;
    int combo, i;
    short index;
    ModelInstance *model;
    ModelPart *part;
    ActorCollision *other, *contact;
    AttackDefinition *attack;
    WeaponDefinition *weapon = CurrentActor->weapon;

    if (CurrentActorMotion->action <= ACTOR_ACTION_STEALTH_DRAWING)
    {
        if (CurrentActorMotion->action >= ACTOR_ACTION_STEALTH_FRONT)
        {
            i = CurrentActor->flags & ACTOR_STEALTH_CONTACT_MASK;
            if (CurrentActorMotion->action == ACTOR_ACTION_STEALTH_FALLING)
                i &= ~ACTOR_AIRBORNE;
            if ((CurrentActorPosition->vy != CurrentActor->target->position->vy &&
                 CurrentActorMotion->action != ACTOR_ACTION_STEALTH_FALLING) || !CurrentActor->target->target || i)
            {
                if (CurrentActorMotion->count < CurrentActorMotion->motion->time * 2 / 3)
                {
                    CurrentAction = ACTOR_ACTION_ATTACK_START;
                    CurrentActionSpeed = 1;
                    PlayActorVoice(CurrentActor, 5);
                }
                else
                    RecoverCurrentActor();
                if (CurrentActor->kind == ACTOR_KIND_TATSUMARU)
                    SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                           WEAPON_SWAP_RESTORE);
                CurrentActor->target = 0;
                *CurrentActorPosition = StealthAttackOrigin;
            }
            if (CurrentActorMotion->count == CurrentActorMotion->motion->time - 1 ||
                CurrentActorMotion->loop > 0)
            {
                CommitActorRootPosition();
                CurrentActor->model->parts[0].coord.coord.t[0] =
                    CurrentActor->model->parts[0].coord.coord.t[2] = 0;
                RecoverCurrentActor();
                ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed);
                CurrentActionSpeed = 0;
                CurrentActorMotion->count = 0;
                CurrentActorRotation->vy += CurrentActor->model->parts[0].rotation.vy -
                    CurrentActorMotion->motion->rotation[0]->y;
            }
            if (CurrentActorMotion->count >= 2)
                DrawScreenBlend(0x90, 0, 0, 1);
            return;
        }
    }
    if (CurrentActorMotion->loop == 0 &&
        CurrentActorMotion->count == 1 - CurrentActorMotion->motion->blend)
    {
        if ((CurrentActor->flags & ACTOR_POISONED) && CurrentAction != ACTOR_ACTION_GUARD_RECOIL &&
            (rand() & 1) && UpdateCurrentActorStatus())
            return;
        if (CurrentActor == PlayerActor)
            CurrentActor->target = TrackedActor = FindActor(CurrentActor, -3000);
        for (i = 0; AttackDefinitions[i].clip_id != -1; i++)
            if (AttackDefinitions[i].clip_id == CurrentActorMotion->motion->id)
                break;
        CurrentActor->attack_index = i;
    }
    attack = &AttackDefinitions[CurrentActor->attack_index];
    combo = abs(CurrentActorMotion->count - attack->combo_frame) < ATTACK_COMBO_WINDOW &&
        (CurrentInput & PAD_ATTACK) && (~CurrentActor->pad.previous & PAD_ATTACK);
    /* Steering ends before steering_end and excludes negative blend frames. */
    if (CurrentActor->target && CurrentAction != ACTOR_ACTION_GUARD_RECOIL &&
        CurrentActorMotion->count >= 0 && CurrentActorMotion->count < attack->steering_end)
    {
        i = GetDirection(CurrentActor->target->position->vx - CurrentActorPosition->vx,
                         CurrentActor->target->position->vz - CurrentActorPosition->vz,
                         CurrentActorRotation->vy);
        if (i > CurrentActor->turn)
            CurrentActorRotation->vy += CurrentActor->turn;
        else if (i < -CurrentActor->turn)
            CurrentActorRotation->vy -= CurrentActor->turn;
        UpdateActorVelocity(1);
    }
    /* Paired weapon checks use hold=1/release=0 to select APPLY/RESTORE. */
    switch ((short)(CurrentActorMotion->action - ACTOR_ACTION_ATTACK_BASE))
    {
    case ACTOR_ACTION_ATTACK_START - ACTOR_ACTION_ATTACK_BASE:
        i = 0;
        switch (CurrentActorMotion->motion->id)
        {
        case ACTOR_CLIP_HANNYA_BOW_ATTACK:
            i = CurrentActorMotion->count == 9 ? 1 :
                CurrentActorMotion->count == 49 ? 2 : 0;
            break;
        case ACTOR_CLIP_BUSI_BOW_ATTACK:
            i = CurrentActorMotion->count == 6 ? 1 :
                CurrentActorMotion->count == 40 ? 2 : 0;
            break;
        case ACTOR_CLIP_KISI_GUN_ATTACK:
            if (CurrentActorMotion->count == 22)
                i = 3;
            break;
        case ACTOR_CLIP_SHIUNSAI_ATTACK_START:
            if ((i = CurrentActorMotion->count == 9) ||
                CurrentActorMotion->count == 27)
                SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                       i + WEAPON_SWAP_RESTORE);
            i = 0;
            break;
        }
        if (i)
        {
            switch (i)
            {
            case 1:
                CurrentActor->weapons[ACTOR_WEAPON_SECONDARY] = CurrentActor->weapons[ACTOR_WEAPON_PRIMARY_ALTERNATE];
                PlayActorVoice(CurrentActor, 3);
                break;
            case 2:
            case 3:
                CurrentActor->weapons[ACTOR_WEAPON_SECONDARY] = 0;
                GetMoveVector(&direction,
                    direction.pad = GetHorizontalDistance(CurrentActorPosition, CurrentActor->target->position),
                    0, CurrentActorRotation->vy);
                direction.vx >>= 12;
                direction.vz >>= 12;
                direction.vy = CurrentActor->target->position->vy - CurrentActorPosition->vy;
                if (i == 3)
                    FireActorGun(CurrentActor, CurrentActor->target, &direction);
                else
                {
#if TRIAL_ACTOR_CONTROLS
                    PlayActorVoice(CurrentActor, 2);
                    SpawnArrow(GetModelWorldPoint(&CurrentActor->model->parts[5].coord, 0), &direction);
#else
                    switch (CurrentMap)
                    {
                    case GAME_MAP_GOHDA_CASTLE:
                    case GAME_MAP_KEI_RESCUE:
                    case GAME_MAP_SHADOW_PURSUIT:
                    case GAME_MAP_NINJA_VILLAGE_RAID:
                    case GAME_MAP_SEA_BATTLE:
                        if ((CurrentActor->kind & 0xf0) == 0x40 && rand() % 5 == 0)
                        {
                            FireActorFireArrow(CurrentActor, &direction);
                            break;
                        }
                    default:
                        PlayActorVoice(CurrentActor, 2);
                        SpawnArrow(GetModelWorldPoint(&CurrentActor->model->parts[5].coord, 0), &direction);
                        break;
                    }
#endif
                }
                break;
            }
        }
        else if (combo)
        {
            if (CurrentInput & PAD_RIGHT)
            {
                CurrentAction = ACTOR_ACTION_ATTACK_COMBO_2_RIGHT;
                CurrentActionSpeed = 1;
            }
            else if (CurrentInput & PAD_LEFT)
            {
                CurrentAction = ACTOR_ACTION_ATTACK_COMBO_2_LEFT;
                CurrentActionSpeed = 1;
            }
            else
            {
                CurrentAction = ACTOR_ACTION_ATTACK_COMBO_2;
                CurrentActionSpeed = 1;
            }
        }
        break;
    case ACTOR_ACTION_ATTACK_SPECIAL - ACTOR_ACTION_ATTACK_BASE:
        switch (CurrentActorMotion->motion->id)
        {
        case ACTOR_CLIP_MOTOHIDE_ATTACK_SPECIAL:
            if ((i = CurrentActorMotion->count == 10) ||
                CurrentActorMotion->count == 40)
                SwapCurrentActorWeapons(ACTOR_WEAPON_SECONDARY, ACTOR_WEAPON_SECONDARY_ALTERNATE,
                                       i + WEAPON_SWAP_RESTORE);
            else if (CurrentActorMotion->count == 23)
            {
                GetMoveVector(&direction, 1, 0, CurrentActorRotation->vy);
                direction.vy = 0;
                FireActorGun(CurrentActor, CurrentActor->target, &direction);
            }
            break;
        case ACTOR_CLIP_YUKI_ATTACK_SPECIAL:
            if (CurrentActorMotion->count == 16)
            {
                int projectile;
                VECTOR *delta = GetVectorDifference(CurrentActorPosition, CurrentActor->target->position);
                i = GetDirection(delta->vx, delta->vz, 0) - 192;
                for (projectile = 0; projectile < 4; projectile++, i += 128)
                {
                    GetMoveVector(&direction, 1, 0, i);
                    direction.vy = delta->vy;
                    ThrowActorKunai(CurrentActor, &direction);
                }
                PlayActorVoice(CurrentActor, ACTOR_SOUND_PROJECTILE_RELEASE);
            }
            break;
        case ACTOR_CLIP_SHIUNSAI_ATTACK_SPECIAL:
            if ((i = CurrentActorMotion->count == 12) ||
                CurrentActorMotion->count == 47)
                SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                       i + WEAPON_SWAP_RESTORE);
            break;
        }
        break;
    case ACTOR_ACTION_ATTACK_COMBO_2 - ACTOR_ACTION_ATTACK_BASE:
        if (CurrentActorMotion->motion->id == ACTOR_CLIP_KAGAMI_F5_ATTACK_COMBO_2)
        {
            if ((i = CurrentActorMotion->count == 4) ||
                CurrentActorMotion->count == 7)
                SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                       i + WEAPON_SWAP_RESTORE);
        }
    case ACTOR_ACTION_ATTACK_COMBO_2_RIGHT - ACTOR_ACTION_ATTACK_BASE:
    case ACTOR_ACTION_ATTACK_COMBO_2_LEFT - ACTOR_ACTION_ATTACK_BASE:
        if (combo)
        {
            CurrentAction = ACTOR_ACTION_ATTACK_COMBO_3;
            CurrentActionSpeed = 1;
        }
        break;
    case ACTOR_ACTION_ATTACK_COMBO_3 - ACTOR_ACTION_ATTACK_BASE:
        if (combo)
        {
            CurrentAction = ACTOR_ACTION_ATTACK_COMBO_4;
            CurrentActionSpeed = 1;
        }
        break;
    case ACTOR_ACTION_ATTACK_COMBO_4 - ACTOR_ACTION_ATTACK_BASE:
        if (combo)
        {
            CurrentAction = ACTOR_ACTION_ATTACK_COMBO_5;
            CurrentActionSpeed = 1;
        }
        break;
    case ACTOR_ACTION_ATTACK_RIGHT - ACTOR_ACTION_ATTACK_BASE:
        switch (CurrentActorMotion->motion->id)
        {
        case ACTOR_CLIP_YUKI_ATTACK_RIGHT:
            if (CurrentActorMotion->count == 15)
            {
                VECTOR *delta = GetVectorDifference(CurrentActorPosition, CurrentActor->target->position);
                ThrowActorKunai(CurrentActor, delta);
                PlayActorVoice(CurrentActor, ACTOR_SOUND_PROJECTILE_RELEASE);
            }
            break;
        case ACTOR_CLIP_SHIUNSAI_ATTACK_RIGHT:
            if ((i = CurrentActorMotion->count == 5) ||
                CurrentActorMotion->count == 34)
                SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                       i + WEAPON_SWAP_RESTORE);
            break;
        case ACTOR_CLIP_KAGAMI_F5_ATTACK_RIGHT:
            if ((i = CurrentActorMotion->count == 9) ||
                CurrentActorMotion->count == 12)
                SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                       i + WEAPON_SWAP_RESTORE);
            break;
        }
        if (combo)
        {
            if (CurrentInput & PAD_RIGHT)
            {
                CurrentAction = ACTOR_ACTION_ATTACK_RIGHT_COMBO_RIGHT;
                CurrentActionSpeed = 1;
            }
            else if (CurrentInput & PAD_LEFT)
            {
                CurrentAction = ACTOR_ACTION_ATTACK_RIGHT_COMBO_LEFT;
                CurrentActionSpeed = 1;
            }
        }
        break;
    case ACTOR_ACTION_ATTACK_LEFT - ACTOR_ACTION_ATTACK_BASE:
        switch (CurrentActorMotion->motion->id)
        {
        case ACTOR_CLIP_YUKI_ATTACK_LEFT:
            if (CurrentActorMotion->count == 15)
            {
                VECTOR *delta = GetVectorDifference(CurrentActorPosition, CurrentActor->target->position);
                ThrowActorKunai(CurrentActor, delta);
                PlayActorVoice(CurrentActor, ACTOR_SOUND_PROJECTILE_RELEASE);
            }
            break;
        case ACTOR_CLIP_TATSUMARU_ATTACK_LEFT:
            if ((i = CurrentActorMotion->count == 5) ||
                CurrentActorMotion->count == 31)
                SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                       i + WEAPON_SWAP_RESTORE);
            break;
        case ACTOR_CLIP_SHIUNSAI_ATTACK_LEFT:
            if ((i = CurrentActorMotion->count == 12) ||
                CurrentActorMotion->count == 37)
                SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                       i + WEAPON_SWAP_RESTORE);
            break;
        case ACTOR_CLIP_KAGAMI_F5_ATTACK_LEFT:
            if ((i = CurrentActorMotion->count == 10) ||
                CurrentActorMotion->count == 14)
                SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                       i + WEAPON_SWAP_RESTORE);
            break;
        }
        if (combo)
        {
            if (CurrentInput & PAD_LEFT)
            {
                CurrentAction = ACTOR_ACTION_ATTACK_LEFT_COMBO_LEFT;
                CurrentActionSpeed = 1;
            }
            else if (CurrentInput & PAD_RIGHT)
            {
                CurrentAction = ACTOR_ACTION_ATTACK_LEFT_COMBO_RIGHT;
                CurrentActionSpeed = 1;
            }
        }
        break;
    case ACTOR_ACTION_ATTACK_FORWARD - ACTOR_ACTION_ATTACK_BASE:
        switch (CurrentActorMotion->motion->id)
        {
        case ACTOR_CLIP_TATSUMARU_ATTACK_FORWARD:
            if ((i = CurrentActorMotion->count == 2) ||
                CurrentActorMotion->count == 30)
                SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                       i + WEAPON_SWAP_RESTORE);
            break;
        case ACTOR_CLIP_SHIUNSAI_ATTACK_FORWARD:
            if ((i = CurrentActorMotion->count == 10) ||
                CurrentActorMotion->count == 50)
                SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                       i + WEAPON_SWAP_RESTORE);
            break;
        case ACTOR_CLIP_KAGAMI_F5_ATTACK_FORWARD:
            if ((i = CurrentActorMotion->count == 11) ||
                CurrentActorMotion->count == 16)
                SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                       i + WEAPON_SWAP_RESTORE);
            break;
        }
        break;
    case ACTOR_ACTION_ATTACK_AIR - ACTOR_ACTION_ATTACK_BASE:
        if ((CurrentActor->flags & ACTOR_FLOOR_CONTACT) ||
            (short)CurrentActor->height >= CurrentActor->terrain.height)
        {
            if (CurrentActor->health == 0)
            {
                CurrentActorMotion->action = ACTOR_ACTION_FALL;
                ControlCurrentActorTransitions();
                return;
            }
            CurrentAction = ACTOR_ACTION_ATTACK_LAND;
            CurrentActionSpeed = 1;
            CurrentActorMotion->loop = 0;
        }
        else if (CurrentActorMotion->loop > 0)
            CurrentActorMotion->loop = MOTION_LOOP_STOPPED;
        else if (CurrentActorMotion->count == 1 &&
                 CurrentActorMotion->motion->id == ACTOR_CLIP_TATSUMARU_ATTACK_AIR)
            SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                   WEAPON_SWAP_APPLY);
        break;
    case ACTOR_ACTION_ATTACK_LAND - ACTOR_ACTION_ATTACK_BASE:
        if (CurrentActorMotion->count == 1)
        {
            RumbleActor(CurrentActor, 2, 1);
            if ((CurrentActor->terrain.material & TERRAIN_CLASS_MASK) == TERRAIN_WATER)
            {
                SpawnWaterSplash(CurrentActorPosition, 0x400);
                PlayActorVoice(CurrentActor, ACTOR_SOUND_SPLASH);
                if (CurrentActor == PlayerActor)
                    SetActorAlert(ACTOR_ALERT_HALF_DURATION);
            }
            else
            {
                SpawnSmoke(CurrentActorPosition, SMOKE_DUST);
                PlayActorVoice(CurrentActor, ACTOR_SOUND_LAND);
            }
        }
        else if (CurrentActorMotion->motion->id == ACTOR_CLIP_TATSUMARU_ATTACK_LAND &&
                 CurrentActorMotion->count == 18)
            SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                   WEAPON_SWAP_RESTORE);
        break;
    case ACTOR_ACTION_ATTACK_TURN_BACK - ACTOR_ACTION_ATTACK_BASE:
        if (CurrentActorMotion->loop > 0)
        {
            CurrentActorRotation->vy += 2048;
            CurrentActor->model->parts[0].rotation.vy += 2048;
        }
        break;
    case ACTOR_ACTION_GUARD_RECOIL - ACTOR_ACTION_ATTACK_BASE:
        CurrentActorVelocity->vx -= CurrentActorVelocity->vx >> 4;
        CurrentActorVelocity->vz -= CurrentActorVelocity->vz >> 4;
        break;
    }
    if (CurrentActorMotion->loop != 0 && CurrentAction != ACTOR_ACTION_ATTACK_AIR)
    {
        if (++CurrentActorMotion->loop < 0)
            return;
        if (CurrentAction == ACTOR_ACTION_GUARD_RECOIL || CurrentActorMotion->loop > 0)
            RecoverCurrentActor();
    }
    if (CurrentAction == ACTOR_ACTION_GUARD_RECOIL)
        return;
    if (CurrentActorMotion->action != CurrentAction)
    {
        SetActorWeaponContacts(CurrentActor, WEAPON_CONTACTS_STOP_TRAILS);
        i = CurrentActorMotion->action;
        if (ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed) != -1)
        {
            CommitActorRootPosition();
            if ((i >= ACTOR_ACTION_ATTACK_RIGHT && i <= ACTOR_ACTION_ATTACK_LEFT_COMBO_RIGHT) ||
                i == ACTOR_ACTION_ATTACK_SPECIAL)
                CurrentActorRotation->vy += CurrentActor->model->parts[0].rotation.vy -
                    CurrentActorMotion->motion->rotation[0]->y;
            CurrentActor->model->parts[0].rotation.vy = CurrentActorMotion->motion->rotation[0]->y;
            SetActorWeaponContacts(CurrentActor, WEAPON_CONTACTS_STOP_TRAILS);
        }
        return;
    }
    if (attack->clip_id == -1 || CurrentActorMotion->loop != 0)
        return;
    if (CurrentActorMotion->count == attack->contact_start)
    {
        SetActorWeaponContacts(CurrentActor, WEAPON_CONTACTS_ENABLE);
        RumbleActor(CurrentActor, 1, 2);
        if (CurrentAction != ACTOR_ACTION_ATTACK_LAND)
        {
            if (CurrentActor->flags & ACTOR_CONFUSED)
                PlayActorVoice(CurrentActor, rand() & 1 ? ACTOR_VOICE_HURT : ACTOR_VOICE_HURT_ALT);
            else
                PlayActorVoice(CurrentActor, 2);
        }
    }
    else if (CurrentActorMotion->count == attack->contact_end &&
             CurrentActorMotion->action != ACTOR_ACTION_ATTACK_AIR)
        SetActorWeaponContacts(CurrentActor, WEAPON_CONTACTS_DISABLE);
    if (CurrentActorMotion->count > attack->contact_start && CurrentActorMotion->count < attack->contact_end)
    {
        model = CurrentActor->model;
        for (i = 0; i < model->header->part_count; i++)
        {
            VECTOR midpoint;
            part = &model->parts[i];
            if ((combo = part->rotation.pad) < 0)
                continue;
            other = &ActorCollisions[combo];
            if (other->offset.flags != COLLISION_WEAPON || !other->position.pad)
                continue;
            NextModelCollision(0, 0);
            contact = other;
next_contact:
            index = (short)NextModelCollision(part, -1);
contact_result:
            if (index < 0)
                continue;
            other = &ActorCollisions[index];
            if (other->offset.flags != COLLISION_WEAPON)
            {
                index = (short)NextModelCollision(part, -1);
                goto contact_result;
            }
            contact->offset.flags |= COLLISION_DISABLED;
            other->offset.flags |= COLLISION_DISABLED;
            PlayActorVoice(CurrentActor, ACTOR_SOUND_WEAPON_CLASH);
            midpoint.vx = (contact->position.vx + other->position.vx) / 2;
            midpoint.vy = (contact->position.vy + other->position.vy) / 2;
            midpoint.vz = (contact->position.vz + other->position.vz) / 2;
            SpawnHitSparks(&midpoint, HIT_SPARK_IMPACT);
            other->owner->motion.loop = -ATTACK_CLASH_PAUSE;
            CurrentActorMotion->loop = -ATTACK_CLASH_PAUSE;
            goto next_contact;
        }
    }
    if (CurrentActorMotion->count == attack->trail_start)
    {
        for (i = 0; weapon->kind == CurrentActor->weapon->kind; weapon++)
            if (weapon->radius && (attack->part_mask & (1 << weapon->part)))
            {
                if (CurrentActor->weapon_trails[i])
                    UpdateWeaponTrail(CurrentActor->weapon_trails[i], 0);
                CurrentActor->weapon_trails[i++] = CreateWeaponTrail();
            }
        if (rand() & 1)
            PlayActorVoice(CurrentActor, attack->power < 20 ?
                ACTOR_VOICE_EXERTION : ACTOR_VOICE_EXERTION_ALT);
    }
    else if (CurrentActorMotion->count == attack->trail_end && CurrentAction != ACTOR_ACTION_ATTACK_AIR)
    {
        for (i = 0; i < 4; i++)
            if (CurrentActor->weapon_trails[i])
            {
                UpdateWeaponTrail(CurrentActor->weapon_trails[i], 0);
                CurrentActor->weapon_trails[i] = 0;
            }
    }
}
