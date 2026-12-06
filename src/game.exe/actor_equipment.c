#include "actor.h"

void EquipCurrentActorWeapon(short mode)
{
    WeaponDefinition *weapon = CurrentActor->weapon;
    ModelInstance *model;
    short index, slot;

    if ((unsigned short)mode < WEAPON_ADD_CONTACTS)
    {
        if (mode == WEAPON_DRAW && (CurrentActor->flags & ACTOR_WEAPON_DRAWN))
            return;
        if (mode == WEAPON_SHEATHE && !(CurrentActor->flags & ACTOR_WEAPON_DRAWN))
            return;
        CurrentActor->flags ^= ACTOR_WEAPON_DRAWN;
        switch (weapon->kind & WEAPON_DRAW_SWAP_MASK)
        {
        case WEAPON_DRAW_SWAP_NONE:
            break;
        case WEAPON_DRAW_SWAP_BOTH:
            SwapCurrentActorWeapons(ACTOR_WEAPON_SECONDARY, ACTOR_WEAPON_SECONDARY_ALTERNATE,
                                   WEAPON_SWAP_UNCONDITIONAL);
            /* Exchange the secondary pair first, then the primary pair. */
        case WEAPON_DRAW_SWAP_PRIMARY:
            SwapCurrentActorWeapons(ACTOR_WEAPON_PRIMARY, ACTOR_WEAPON_PRIMARY_ALTERNATE,
                                   WEAPON_SWAP_UNCONDITIONAL);
            break;
        }
    }
    model = CurrentActor->model;
    if (mode == WEAPON_DRAW || mode == WEAPON_ADD_CONTACTS)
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
        if (mode == WEAPON_CONTACTS_STOP_TRAILS)
        {
            for (index = 0; index < 4; index++)
                if (actor->weapon_trails[index])
                {
                    UpdateWeaponTrail(actor->weapon_trails[index], 0);
                    actor->weapon_trails[index] = 0;
                }
        }
        mode = mode == WEAPON_CONTACTS_ENABLE ? COLLISION_WEAPON :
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
    case WEAPON_SWAP_RESTORE:
        if (!(CurrentActor->flags & ACTOR_WEAPON_SWAP_ACTIVE))
            return;
        PlayActorVoice(CurrentActor, ACTOR_VOICE_SHEATHE_WEAPON);
        CurrentActor->flags &= ~ACTOR_WEAPON_SWAP_ACTIVE;
        break;
    case WEAPON_SWAP_APPLY:
        if (CurrentActor->flags & ACTOR_WEAPON_SWAP_ACTIVE)
            return;
        PlayActorVoice(CurrentActor, ACTOR_VOICE_DRAW_WEAPON);
        CurrentActor->flags |= ACTOR_WEAPON_SWAP_ACTIVE;
        break;
    }
    weapon = CurrentActor->weapons[first];
    CurrentActor->weapons[first] = CurrentActor->weapons[second];
    CurrentActor->weapons[second] = weapon;
}
