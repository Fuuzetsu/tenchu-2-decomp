#include "actor_ai.h"

int rand(void);

/* This callback uses phase as a caltrop-request latch, not a melee phase. */
enum RangedCaltropState {
    RANGED_CALTROPS_READY = 0,
    RANGED_CALTROPS_REQUESTED = 1
};

enum {
    RANGED_GUN_SUBTYPE = 4, /* Weapon kind 0x4004 uses the juu model. */
    RANGED_KEEP_SIGHT_RANGE = 20000,
    RANGED_COMBO_RANGE = 20000,
    RANGED_COMBO_ANGLE = 500,
    RANGED_RETREAT_RANGE = 5500,
    RANGED_BACKSTEP_NEAR_RANGE = 1500,
    RANGED_BACKSTEP_FAR_RANGE = 3000,
    RANGED_CALTROP_ESCAPE_RANGE = 3500,
    RANGED_APPROACH_RANGE = 15000
};

short ThinkActorRanged(void)
{
    short input = 0;
    int subtype = CurrentActor->weapon->kind & WEAPON_SUBTYPE_MASK;

    if (CurrentActorThinking->target_distance < RANGED_KEEP_SIGHT_RANGE &&
        ActorVisibility != ACTOR_SIGHT_LOST)
        ActorVisibility = ACTOR_SIGHT_UNCHANGED;
    if (CurrentActorThinking->forced_input || CurrentActor->state == ACTOR_STATE_ITEM)
        return input;
    if (CurrentActor->state == ACTOR_STATE_ATTACK)
        return GetActorComboInput(RANGED_COMBO_RANGE, RANGED_COMBO_ANGLE);
    if (CurrentActor->state == ACTOR_STATE_JUMP)
        return input;
    if (CurrentActor->flags & ACTOR_ATTACK_CONTACT)
        CurrentActorThinking->input_ticks += ACTOR_COMBAT_CONTACT_TICKS;
    if (CurrentActorThinking->target_distance < RANGED_RETREAT_RANGE)
    {
        if (ActorFacingAngle < 1000)
        {
            input = GetActorMovementInput(0, 0) & PAD_HORIZONTAL;
            if (CurrentActorThinking->target_distance < RANGED_BACKSTEP_NEAR_RANGE ||
                CurrentActorThinking->target_distance > RANGED_BACKSTEP_FAR_RANGE)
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
            if (CurrentActorThinking->target_distance > RANGED_CALTROP_ESCAPE_RANGE)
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
        if (ActorFacingAngle < 200 && CurrentActorThinking->input_ticks >
            GameDifficulty * ACTOR_COMBAT_WAIT_PER_DIFFICULTY &&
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
        else if (CurrentActorThinking->target_distance > RANGED_APPROACH_RANGE)
            input = GetActorMovementInput(0, 0);
    /* A turn or item request here replaces the attack selected above. */
    aim:
        if (CurrentActorThinking->target_angle > ACTOR_COMBAT_TURN_ANGLE)
            input = PAD_RIGHT;
        else if (CurrentActorThinking->target_angle < -ACTOR_COMBAT_TURN_ANGLE)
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
