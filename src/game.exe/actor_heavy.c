#include "actor_ai.h"

int rand(void);
int abs(int value);

short ThinkActorHeavy(void)
{
    short input = 0;
    short decision_frame;

    if (CurrentActorThinking->forced_input || CurrentActor->state == ACTOR_STATE_ITEM)
        return 0;
    if (CurrentActor->state == ACTOR_STATE_JUMP)
    {
        int jump_input = (short)PAD_ATTACK;
        if (CurrentActorThinking->target_distance >= 3000)
            jump_input = 0;
        return jump_input;
    }
    if (CurrentActor->motion.action == ACTOR_ACTION_GUARD_RECOIL)
        return ((rand() & 255) < ActorCombatProbabilities[GameDifficulty]) << 6;
    if ((CurrentActor->motion.action == ACTOR_ACTION_READY_DODGE_RIGHT ||
         CurrentActor->motion.action == ACTOR_ACTION_READY_DODGE_LEFT) &&
        ActorFacingAngle < 200)
    {
        ActorFacingAngle = 0;
        CurrentActor->rotation->vy += CurrentActorThinking->target_angle;
        CurrentActorThinking->target_angle = 0;
    }
    if (CurrentActor->flags & ACTOR_ATTACK_CONTACT)
        CurrentActorThinking->input_ticks += 10;
    if (CurrentActorThinking->phase == ACTOR_MELEE_CHASE)
    {
        input = GetActorChaseInput(3000);
        if (!input || (ActorThinkingFlags & ACTOR_ATTACK_CONTACT))
        {
            CurrentActorThinking->phase = ACTOR_MELEE_ENGAGE;
            CurrentActorThinking->decision_code = 200;
        }
        if (CurrentActorThinking->target_distance > 8000 && ActorFacingAngle < 100 &&
            !CurrentActorMotion->count && !(rand() % 5))
        {
            input = (PAD_JUMP | PAD_UP);
            CurrentActorThinking->decision_code = 202;
        }
        CurrentActorThinking->input_ticks = 0;
    }
    else
    {
        CurrentActorThinking->decision_code = 555;
        if (CurrentActorThinking->target_angle > 200)
            input = PAD_RIGHT;
        else if (CurrentActorThinking->target_angle < -200)
            input = PAD_LEFT;
        decision_frame = CurrentActor->motion.count % ACTOR_MELEE_DECISION_FRAMES;
        if (decision_frame)
        {
            input = CurrentActor->pad.buttons & (0xffff & ~(PAD_ATTACK | PAD_USE_ITEM));
            if (CurrentActorThinking->target_distance < 3000)
            {
                if (CurrentActor->target->state == ACTOR_STATE_ATTACK &&
                    abs(CurrentActorThinking->player_angle) < 512)
                {
                    if ((rand() & 255) < ActorCombatProbabilities[GameDifficulty])
                        input |= PAD_DOWN;
                }
                else if (ActorFacingAngle < 200)
                {
                    if ((GameDifficulty == 0 && abs(CurrentActorThinking->player_angle) > 512) ||
                        !(rand() & 3))
                    {
                        input = PAD_ATTACK;
                        CurrentActorThinking->decision_code = 10;
                        if (!(rand() & 3))
                            input = (PAD_ATTACK | PAD_UP | PAD_DOWN);
                    }
                }
            }
            CurrentActorThinking->decision_code = 777;
            return input;
        }
        if (CurrentActorThinking->target_distance > 5000)
        {
            ActorThinking *thinking;

            if (CurrentActor->inventory[ITEM_HEALING_POTION] &&
                CurrentActor->health < (CurrentActor->max_health >> 1))
                input = GetActorItemInput(ITEM_HEALING_POTION);
            thinking = CurrentActorThinking;
            thinking->phase = ACTOR_MELEE_CHASE;
            thinking->chase_offset.vx = 0;
            thinking->chase_offset.vy = 0;
            thinking->chase_offset.vz = 0;
            CurrentActorThinking->decision_code = 1;
            return input;
        }
        if (ActorThinkingFlags & ACTOR_TERRAIN_BLOCKED)
            CurrentActorThinking->phase = ACTOR_MELEE_CHASE;
        if (CurrentActorThinking->target_distance < 3000)
        {
            if (ActorFacingAngle < 200)
            {
                if ((CurrentActorThinking->input_ticks > GameDifficulty * 10 ||
                     (GameDifficulty < 2 && abs(CurrentActorThinking->player_angle) > 512)) &&
                    (rand() & 255) < ActorCombatProbabilities[GameDifficulty])
                {
                    input = PAD_ATTACK;
                    CurrentActorThinking->decision_code = 10;
                    if (!(rand() & 3))
                        input = (PAD_ATTACK | PAD_UP | PAD_DOWN);
                }
                else
                {
                    if (CurrentActor->target->state == ACTOR_STATE_ATTACK)
                        goto guard;
                    else if ((ActorPlayerInput & PAD_DOWN) && !(rand() & 3))
                        input = ChooseActorCombatItem(ACTOR_COMBAT_ITEM_BOMBS);
                }
            }
            else if (ActorFacingAngle < 512)
            {
                if (CurrentActor->target->state == ACTOR_STATE_ATTACK)
                    goto guard;
                else if ((ActorPlayerInput & PAD_DOWN) && !(rand() & 3))
                    input = ChooseActorCombatItem(ACTOR_COMBAT_ITEM_BOMBS);
            }
            else if (ActorFacingAngle < 1280)
            {
                if (CurrentActor->target->state == ACTOR_STATE_ATTACK &&
                    abs(CurrentActorThinking->player_angle) < 512)
                {
                guard:
                    if ((rand() & 255) < ActorCombatProbabilities[GameDifficulty])
                        input |= PAD_DOWN;
                }
                else if (CurrentActorThinking->input_ticks > GameDifficulty * 10 &&
                         (rand() & 255) < ActorCombatProbabilities[GameDifficulty])
                {
                    CurrentActorThinking->decision_code = 10;
                    if (!(rand() & 3))
                        input = (PAD_ATTACK | PAD_UP | PAD_DOWN);
                    else
                        input |= PAD_ATTACK;
                }
            }
            else if (abs(CurrentActorThinking->player_angle) < 512)
                input = PAD_UP;
            else
                input = CurrentActorThinking->target_angle > 0 ? PAD_RIGHT : PAD_LEFT;
        }
        else if (CurrentActorThinking->target_distance < 4000)
        {
            if (!(rand() & 15) && ActorFacingAngle < 500)
                input = ChooseActorCombatItem(ACTOR_COMBAT_ITEM_BOMBS);
            if (input & PAD_USE_ITEM)
                return input;
            if (ActorFacingAngle < 512)
            {
                if (CurrentActor->health < (CurrentActor->max_health >> 1) &&
                    (rand() & 255) < ActorCombatProbabilities[GameDifficulty])
                {
                    input = ChooseActorCombatItem(ACTOR_COMBAT_ITEM_BOMBS | ACTOR_COMBAT_ITEM_PROJECTILES);
                    if (!input || CurrentActor->target->state == ACTOR_STATE_HURT)
                    {
                        input = PAD_ATTACK;
                        if (CurrentActor->kind == 0xe1 && (rand() & 1))
                            input = (PAD_ATTACK | PAD_UP | PAD_DOWN);
                    }
                }
                else if (rand() & 3)
                    input = PAD_UP;
            }
            else
                input = CurrentActorThinking->target_angle > 0 ? PAD_RIGHT : PAD_LEFT;
        }
        else
        {
            if (ActorFacingAngle < 500)
            {
                if (rand() & 1)
                {
                    if (CurrentActorThinking->floor_heights[ACTOR_AHEAD] != TERRAIN_MISSING &&
                        CurrentActorThinking->floor_heights[ACTOR_AHEAD] < 3000)
                        input = GetActorCommandInput(ACTOR_ACTION_READY_DODGE_FORWARD);
                }
                else if (rand() & 1)
                    input = GetActorCommandInput(ACTOR_ACTION_ATTACK_FORWARD);
                else if (CurrentActor->inventory[ITEM_HEALING_POTION] &&
                         CurrentActor->health < (CurrentActor->max_health >> 1))
                    input = GetActorItemInput(ITEM_HEALING_POTION);
                else if (!(rand() & 3))
                    ChangeCurrentActorAction(ACTOR_ACTION_TAUNT, 1);
                CurrentActorThinking->decision_code = 31;
            }
            else
            {
                if (rand() & 1)
                    input |= PAD_UP;
                CurrentActorThinking->decision_code = 30;
            }
        }
    }
    return input;
}
