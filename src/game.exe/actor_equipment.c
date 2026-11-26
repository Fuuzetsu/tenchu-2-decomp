#include "actor.h"

void EquipCurrentActorWeapon(short mode)
{
    WeaponDefinition *weapon = CurrentActor->weapon;
    ModelInstance *model;
    short index, slot;

    if ((unsigned short)mode < 2)
    {
        if (mode == 0 && (CurrentActor->flags & ACTOR_WEAPON_DRAWN))
            return;
        if (mode == 1 && !(CurrentActor->flags & ACTOR_WEAPON_DRAWN))
            return;
        CurrentActor->flags ^= ACTOR_WEAPON_DRAWN;
        switch (weapon->kind & 0xf00)
        {
        case 0:
            break;
        case 0x200:
            SwapCurrentActorWeapons(1, 4, 0);
            /* Two-weapon groups also exchange the first pair. */
        case 0x100:
            SwapCurrentActorWeapons(0, 3, 0);
            break;
        }
    }
    model = CurrentActor->model;
    if (mode == 0 || mode == 2)
    {
        do
        {
            if (weapon->radius)
            {
                slot = SetModelPartCollision(&model->parts[weapon->part], 1);
                setVector(&ActorCollisions[slot].offset,
                          weapon->center[0], weapon->center[1], weapon->center[2]);
                setVector(&ActorCollisions[slot].size,
                          weapon->radius, weapon->radius, weapon->radius);
                ActorCollisions[slot].owner = CurrentActor;
                ActorCollisions[slot].offset.flags = COLLISION_WEAPON | COLLISION_DISABLED;
            }
            weapon++;
        } while (weapon->kind == CurrentActor->weapon->kind);
    }
    else
    {
        for (index = 0; index < model->header->part_count; index++)
        {
            slot = (model->parts + index)->rotation.pad;
            if (slot >= 0 && (ActorCollisions[slot].offset.flags & COLLISION_WEAPON))
                SetModelPartCollision(&model->parts[index], 0);
        }
    }
}

void SetActorWeaponContacts(Actor *actor, short mode)
{
    ModelInstance *model = actor->model;
    unsigned int mask = AttackDefinitions[actor->attack_index].part_mask;
    short index, slot;

    if (actor->flags & ACTOR_WEAPON_DRAWN)
    {
        if (mode == 1)
        {
            for (index = 0; index < 4; index++)
                if (actor->weapon_trails[index])
                {
                    UpdateWeaponTrail(actor->weapon_trails[index], 0);
                    actor->weapon_trails[index] = 0;
                }
        }
        mode = mode == 0 ? COLLISION_WEAPON :
            (mask = 0xffffffff, COLLISION_WEAPON | COLLISION_DISABLED);
        for (index = 0; index < model->header->part_count; index++)
        {
            slot = (model->parts + index)->rotation.pad;
            /* R3000 SLLV repeats the attack mask for parts 32..63. */
            if (slot >= 0 && (ActorCollisions[slot].offset.flags & COLLISION_WEAPON) &&
                (mask & (1 << index)))
                ActorCollisions[slot].offset.flags = mode;
        }
    }
}

void SwapCurrentActorWeapons(short first, short second, short mode)
{
    ModelInstance *weapon;

    switch (mode)
    {
    case 1:
        if (!(CurrentActor->flags & 0x200000))
            return;
        PlayActorVoice(CurrentActor, 1);
        CurrentActor->flags &= ~0x200000;
        break;
    case 2:
        if (CurrentActor->flags & 0x200000)
            return;
        PlayActorVoice(CurrentActor, 0);
        CurrentActor->flags |= 0x200000;
        break;
    }
    weapon = CurrentActor->weapons[first];
    CurrentActor->weapons[first] = CurrentActor->weapons[second];
    CurrentActor->weapons[second] = weapon;
}
