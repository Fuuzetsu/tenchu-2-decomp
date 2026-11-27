#include "actor_ai.h"

int rand(void);

short ThinkActorRanged(void)
{
    short input = 0;
    int weapon = CurrentActor->weapon->kind & 255;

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
            CurrentActorThinking->phase = 0;
        }
        else
        {
            input = PAD_UP;
            if (CurrentActorThinking->target_distance > 3500)
            {
                if (CurrentActor->inventory[ITEM_CALTROPS] && !(rand() & 3) && !CurrentActorThinking->phase)
                {
                    CurrentActorThinking->decision_code = 4;
                    input = GetActorItemInput(ITEM_CALTROPS);
                    if (!input)
                        input = PAD_UP;
                    else
                        CurrentActorThinking->phase = 1;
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
            if (weapon == 4)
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
