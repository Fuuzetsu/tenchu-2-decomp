#include "actor_ai.h"
#include "actor_damage.h"
#include "item.h"

int abs(int value);
int rand(void);

#define SWAP_WEAPON_AT(hold, release, first, spare) \
    if ((i = CurrentActorMotion->count == (hold)) || \
        CurrentActorMotion->count == (release)) \
        SwapCurrentActorWeapons(first, spare, i + WEAPON_SWAP_RESTORE)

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

    if (CurrentActorMotion->action <= 0x926 && CurrentActorMotion->action >= 0x920)
    {
        i = CurrentActor->flags & 0x2f000;
        if (CurrentActorMotion->action == 0x924)
            i &= ~0x1000;
        if ((CurrentActorPosition->vy != CurrentActor->target->position->vy &&
             CurrentActorMotion->action != 0x924) || !CurrentActor->target->target || i)
        {
            if (CurrentActorMotion->count < CurrentActorMotion->motion->time * 2 / 3)
            {
                CurrentAction = 0x900;
                CurrentActionSpeed = 1;
                PlayActorVoice(CurrentActor, 5);
            }
            else
                RecoverCurrentActor();
            if (CurrentActor->kind == 2)
                SwapCurrentActorWeapons(0, 3, WEAPON_SWAP_RESTORE);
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
    if (CurrentActorMotion->loop == 0 &&
        CurrentActorMotion->count == 1 - CurrentActorMotion->motion->blend)
    {
        if ((CurrentActor->flags & ACTOR_POISONED) && CurrentAction != 0x916 &&
            (rand() & 1) && UpdateCurrentActorStatus())
            return;
        if (CurrentActor == PlayerActor)
            CurrentActor->target = TrackedActor = FindActor(CurrentActor, -3000);
        for (i = 0; AttackDefinitions[i].motion != -1; i++)
            if (AttackDefinitions[i].motion == CurrentActorMotion->motion->id)
                break;
        CurrentActor->attack_index = i;
    }
    attack = &AttackDefinitions[CurrentActor->attack_index];
    combo = abs(CurrentActorMotion->count - attack->combo_frame) < 4 &&
        (CurrentInput & PAD_ATTACK) && (~CurrentActor->pad.previous & PAD_ATTACK);
    if (CurrentActor->target && CurrentAction != 0x916 &&
        CurrentActorMotion->count >= 0 && CurrentActorMotion->count < attack->steering)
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
    switch ((short)(CurrentActorMotion->action - 0x900))
    {
    case 0:
        i = 0;
        switch (CurrentActorMotion->motion->id)
        {
        case 0x205:
            i = CurrentActorMotion->count == 9 ? 1 :
                CurrentActorMotion->count == 49 ? 2 : 0;
            break;
        case 0x2bc:
            i = CurrentActorMotion->count == 6 ? 1 :
                CurrentActorMotion->count == 40 ? 2 : 0;
            break;
        case 0x418:
            if (CurrentActorMotion->count == 22)
                i = 3;
            break;
        case 0x10c:
            SWAP_WEAPON_AT(9, 27, 0, 3);
            i = 0;
            break;
        }
        if (i)
        {
            switch (i)
            {
            case 1:
                CurrentActor->weapons[1] = CurrentActor->weapons[3];
                PlayActorVoice(CurrentActor, 3);
                break;
            case 2:
            case 3:
                CurrentActor->weapons[1] = 0;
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
                    case 4: case 5: case 6: case 17: case 21:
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
                CurrentAction = 0x902;
                CurrentActionSpeed = 1;
            }
            else if (CurrentInput & PAD_LEFT)
            {
                CurrentAction = 0x903;
                CurrentActionSpeed = 1;
            }
            else
            {
                CurrentAction = 0x901;
                CurrentActionSpeed = 1;
            }
        }
        break;
    case 0x15:
        switch (CurrentActorMotion->motion->id)
        {
        case 0x48f:
            SWAP_WEAPON_AT(10, 40, 1, 4);
            else if (CurrentActorMotion->count == 23)
            {
                GetMoveVector(&direction, 1, 0, CurrentActorRotation->vy);
                direction.vy = 0;
                FireActorGun(CurrentActor, CurrentActor->target, &direction);
            }
            break;
        case 0x177:
            if (CurrentActorMotion->count == 16)
            {
                VECTOR *delta = GetVectorDifference(CurrentActorPosition, CurrentActor->target->position);
                i = GetDirection(delta->vx, delta->vz, 0) - 192;
                for (combo = 0; combo < 4; combo++, i += 128)
                {
                    GetMoveVector(&direction, 1, 0, i);
                    direction.vy = delta->vy;
                    ThrowActorKunai(CurrentActor, &direction);
                }
                PlayActorVoice(CurrentActor, 33);
            }
            break;
        case 0x110:
            SWAP_WEAPON_AT(12, 47, 0, 3);
            break;
        }
        break;
    case 1:
        if (CurrentActorMotion->motion->id == 0x4e1)
        {
            SWAP_WEAPON_AT(4, 7, 0, 3);
        }
    case 2:
    case 3:
        if (combo)
        {
            CurrentAction = 0x904;
            CurrentActionSpeed = 1;
        }
        break;
    case 4:
        if (combo)
        {
            CurrentAction = 0x905;
            CurrentActionSpeed = 1;
        }
        break;
    case 5:
        if (combo)
        {
            CurrentAction = 0x906;
            CurrentActionSpeed = 1;
        }
        break;
    case 7:
        switch (CurrentActorMotion->motion->id)
        {
        case 0x510:
            if (CurrentActorMotion->count == 15)
            {
                VECTOR *delta = GetVectorDifference(CurrentActorPosition, CurrentActor->target->position);
                ThrowActorKunai(CurrentActor, delta);
                PlayActorVoice(CurrentActor, 33);
            }
            break;
        case 0x10d:
            SWAP_WEAPON_AT(5, 34, 0, 3);
            break;
        case 0x4e2:
            SWAP_WEAPON_AT(9, 12, 0, 3);
            break;
        }
        if (combo)
        {
            if (CurrentInput & PAD_RIGHT)
            {
                CurrentAction = 0x908;
                CurrentActionSpeed = 1;
            }
            else if (CurrentInput & PAD_LEFT)
            {
                CurrentAction = 0x909;
                CurrentActionSpeed = 1;
            }
        }
        break;
    case 0xa:
        switch (CurrentActorMotion->motion->id)
        {
        case 0x176:
            if (CurrentActorMotion->count == 15)
            {
                VECTOR *delta = GetVectorDifference(CurrentActorPosition, CurrentActor->target->position);
                ThrowActorKunai(CurrentActor, delta);
                PlayActorVoice(CurrentActor, 33);
            }
            break;
        case 0xbc:
            SWAP_WEAPON_AT(5, 31, 0, 3);
            break;
        case 0x10e:
            SWAP_WEAPON_AT(12, 37, 0, 3);
            break;
        case 0x4e3:
            SWAP_WEAPON_AT(10, 14, 0, 3);
            break;
        }
        if (combo)
        {
            if (CurrentInput & PAD_LEFT)
            {
                CurrentAction = 0x90b;
                CurrentActionSpeed = 1;
            }
            else if (CurrentInput & PAD_RIGHT)
            {
                CurrentAction = 0x90c;
                CurrentActionSpeed = 1;
            }
        }
        break;
    case 0x10:
        switch (CurrentActorMotion->motion->id)
        {
        case 0xbd:
            SWAP_WEAPON_AT(2, 30, 0, 3);
            break;
        case 0x10f:
            SWAP_WEAPON_AT(10, 50, 0, 3);
            break;
        case 0x4e4:
            SWAP_WEAPON_AT(11, 16, 0, 3);
            break;
        }
        break;
    case 0x11:
        if ((CurrentActor->flags & ACTOR_FLOOR_CONTACT) ||
            (short)CurrentActor->height >= CurrentActor->terrain.height)
        {
            if (CurrentActor->health == 0)
            {
                CurrentActorMotion->action = ACTOR_ACTION_FALL;
                ControlCurrentActorTransitions();
                return;
            }
            CurrentAction = 0x912;
            CurrentActionSpeed = 1;
            CurrentActorMotion->loop = 0;
        }
        else if (CurrentActorMotion->loop > 0)
            CurrentActorMotion->loop = -1;
        else if (CurrentActorMotion->count == 1 && CurrentActorMotion->motion->id == 0x4c2)
            SwapCurrentActorWeapons(0, 3, WEAPON_SWAP_APPLY);
        break;
    case 0x12:
        if (CurrentActorMotion->count == 1)
        {
            RumbleActor(CurrentActor, 2, 1);
            if ((CurrentActor->terrain.material & TERRAIN_CLASS_MASK) == TERRAIN_WATER)
            {
                SpawnWaterSplash(CurrentActorPosition, 0x400);
                PlayActorVoice(CurrentActor, 28);
                if (CurrentActor == PlayerActor)
                    SetActorAlert(ACTOR_ALERT_HALF_DURATION);
            }
            else
            {
                SpawnSmoke(CurrentActorPosition, SMOKE_DUST);
                PlayActorVoice(CurrentActor, 23);
            }
        }
        else if (CurrentActorMotion->motion->id == 0x4c3 && CurrentActorMotion->count == 18)
            SwapCurrentActorWeapons(0, 3, WEAPON_SWAP_RESTORE);
        break;
    case 0x13:
        if (CurrentActorMotion->loop > 0)
        {
            CurrentActorRotation->vy += 2048;
            CurrentActor->model->parts[0].rotation.vy += 2048;
        }
        break;
    case 0x16:
        CurrentActorVelocity->vx -= CurrentActorVelocity->vx >> 4;
        CurrentActorVelocity->vz -= CurrentActorVelocity->vz >> 4;
        break;
    }
    if (CurrentActorMotion->loop != 0 && CurrentAction != 0x911)
    {
        if (++CurrentActorMotion->loop < 0)
            return;
        if (CurrentAction == 0x916 || CurrentActorMotion->loop > 0)
            RecoverCurrentActor();
    }
    if (CurrentAction == 0x916)
        return;
    if (CurrentActorMotion->action != CurrentAction)
    {
        SetActorWeaponContacts(CurrentActor, WEAPON_CONTACTS_STOP_TRAILS);
        i = CurrentActorMotion->action;
        if (ChangeCurrentActorAction(CurrentAction, CurrentActionSpeed) != -1)
        {
            CommitActorRootPosition();
            if ((i >= 0x907 && i <= 0x90c) || i == 0x915)
                CurrentActorRotation->vy += CurrentActor->model->parts[0].rotation.vy -
                    CurrentActorMotion->motion->rotation[0]->y;
            CurrentActor->model->parts[0].rotation.vy = CurrentActorMotion->motion->rotation[0]->y;
            SetActorWeaponContacts(CurrentActor, WEAPON_CONTACTS_STOP_TRAILS);
        }
        return;
    }
    if (attack->motion == -1 || CurrentActorMotion->loop != 0)
        return;
    if (CurrentActorMotion->count == attack->contact_start)
    {
        SetActorWeaponContacts(CurrentActor, WEAPON_CONTACTS_ENABLE);
        RumbleActor(CurrentActor, 1, 2);
        if (CurrentAction != 0x912)
        {
            if (CurrentActor->flags & ACTOR_CONFUSED)
                PlayActorVoice(CurrentActor, rand() & 1 ? 13 : 14);
            else
                PlayActorVoice(CurrentActor, 2);
        }
    }
    else if (CurrentActorMotion->count == attack->contact_end && CurrentActorMotion->action != 0x911)
        SetActorWeaponContacts(CurrentActor, WEAPON_CONTACTS_DISABLE);
    if (CurrentActorMotion->count > attack->contact_start && CurrentActorMotion->count < attack->contact_end)
    {
        model = CurrentActor->model;
        for (i = 0; i < model->header->part_count; i++)
        {
            part = &model->parts[i];
            if ((combo = part->rotation.pad) < 0)
                continue;
            other = &ActorCollisions[combo];
            if (other->offset.flags != COLLISION_WEAPON || !other->position.pad)
                continue;
            NextModelCollision(0, 0);
            contact = other;
            while ((index = (short)NextModelCollision(part, -1)) >= 0)
            {
                VECTOR midpoint;
                other = &ActorCollisions[index];
                if (other->offset.flags != COLLISION_WEAPON)
                    continue;
                contact->offset.flags |= COLLISION_DISABLED;
                other->offset.flags |= COLLISION_DISABLED;
                PlayActorVoice(CurrentActor, 31);
                midpoint.vx = (contact->position.vx + other->position.vx) / 2;
                midpoint.vy = (contact->position.vy + other->position.vy) / 2;
                midpoint.vz = (contact->position.vz + other->position.vz) / 2;
                SpawnHitSparks(&midpoint, 0);
                other->owner->motion.loop = -5;
                CurrentActorMotion->loop = -5;
            }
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
            PlayActorVoice(CurrentActor, attack->power < 20 ? 10 : 11);
    }
    else if (CurrentActorMotion->count == attack->trail_end && CurrentAction != 0x911)
    {
        for (i = 0; i < 4; i++)
            if (CurrentActor->weapon_trails[i])
            {
                UpdateWeaponTrail(CurrentActor->weapon_trails[i], 0);
                CurrentActor->weapon_trails[i] = 0;
            }
    }
}

#undef SWAP_WEAPON_AT
