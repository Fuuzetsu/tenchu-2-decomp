#include "actor_ai.h"

int rand(void);

/* This callback uses phase as a caltrop-request latch, not a melee phase. */
enum RangedCaltropState {
    RANGED_CALTROPS_READY = 0,
    RANGED_CALTROPS_REQUESTED = 1
};

enum { RANGED_GUN_SUBTYPE = 4 }; /* Weapon kind 0x4004 uses the juu model. */

short ThinkActorRanged(void)
{
    short input = 0;
    int subtype = CurrentActor->weapon->kind & WEAPON_SUBTYPE_MASK;

    if (CurrentActorThinking->target_distance < 20000 && ActorVisibility != ACTOR_SIGHT_LOST)
        ActorVisibility = ACTOR_SIGHT_UNCHANGED;
    if (CurrentActorThinking->forced_input || CurrentActor->state == ACTOR_STATE_ITEM)
        return input;
    if (CurrentActor->state == ACTOR_STATE_ATTACK)
        return GetActorComboInput(20000, 500);
    if (CurrentActor->state == ACTOR_STATE_JUMP)
        return input;
    if (CurrentActor->flags & ACTOR_ATTACK_CONTACT)
        CurrentActorThinking->input_ticks += 10;
    if (CurrentActorThinking->target_distance < 5500)
    {
        if (ActorFacingAngle < 1000)
        {
            input = GetActorMovementInput(0, 0) & PAD_HORIZONTAL;
            if (CurrentActorThinking->target_distance < 1500 ||
                CurrentActorThinking->target_distance > 3000)
            {
                input |= PAD_DOWN;
                CurrentActorThinking->decision_code = 1;
            }
            else if (!(rand() % 10) && ActorFacingAngle < 200)
            {
                input = PAD_ATTACK;
                CurrentActorThinking->decision_code = 2;
            }
            CurrentActorThinking->phase = RANGED_CALTROPS_READY;
        }
        else
        {
            input = PAD_UP;
            if (CurrentActorThinking->target_distance > 3500)
            {
                if (CurrentActor->inventory[ITEM_CALTROPS] && !(rand() & 3) && CurrentActorThinking->phase == RANGED_CALTROPS_READY)
                {
                    CurrentActorThinking->decision_code = 4;
                    input = GetActorItemInput(ITEM_CALTROPS);
                    if (!input)
                        input = PAD_UP;
                    else
                        CurrentActorThinking->phase = RANGED_CALTROPS_REQUESTED;
                }
                else
                    CurrentActorThinking->decision_code = 3;
            }
            else
                CurrentActorThinking->decision_code = 6;
        }
    }
    else
    {
        if (ActorFacingAngle < 200 && CurrentActorThinking->input_ticks > GameDifficulty * 10 &&
            (rand() & 255) < ActorCombatProbabilities[GameDifficulty])
        {
            if (subtype == RANGED_GUN_SUBTYPE)
            {
                if (CurrentActor->target->state == ACTOR_STATE_WATER)
                {
                    if (rand() & 15)
                        goto aim;
                }
                else if (rand() & 3)
                    goto aim;
            }
            input = PAD_ATTACK;
            CurrentActorThinking->decision_code = 10;
        }
        else if (CurrentActorThinking->target_distance > 15000)
            input = GetActorMovementInput(0, 0);
    aim:
        if (CurrentActorThinking->target_angle > 200)
            input = PAD_RIGHT;
        else if (CurrentActorThinking->target_angle < -200)
            input = PAD_LEFT;
        else if (CurrentActor->inventory[ITEM_GRENADE] && !(rand() % 10))
            input = GetActorItemInput(ITEM_GRENADE);
        else if (CurrentActor->inventory[ITEM_SMOKE_BOMB] && !(rand() % 10))
            input = GetActorItemInput(ITEM_SMOKE_BOMB);
    }
    if (input & PAD_ATTACK)
    {
        CurrentActorRotation->vy += CurrentActorThinking->target_angle;
        CurrentActorThinking->target_angle = 0;
    }
    return input;
}
