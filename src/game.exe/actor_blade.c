#include "actor_ai.h"

int rand(void);
int abs(int value);

short ThinkActorBlade(void)
{
    short input = 0;
    short decision_frame;

    if (CurrentActorThinking->forced_input)
    {
        CurrentActorThinking->decision_code = -1;
        return 0;
    }
    if (CurrentActor->state == ACTOR_STATE_ITEM)
        return 0;
    if (CurrentActor->state == ACTOR_STATE_ATTACK)
        return GetActorComboInput(3000, 800);
    if (CurrentActor->state == ACTOR_STATE_JUMP)
    {
        int jump_input = (short)PAD_ATTACK;
        if (CurrentActorThinking->target_distance >= ACTOR_MELEE_JUMP_ATTACK_RANGE)
            jump_input = 0;
        return jump_input;
    }
    if ((unsigned short)CurrentActor->motion.action -
        (unsigned int)ACTOR_ACTION_READY_DODGE_RIGHT < 2 &&
        ActorFacingAngle < ACTOR_MELEE_DODGE_ALIGN_ANGLE)
    {
        ActorFacingAngle = 0;
        CurrentActor->rotation->vy += CurrentActorThinking->target_angle;
        CurrentActorThinking->target_angle = 0;
    }
    if (CurrentActor->motion.action == ACTOR_ACTION_GUARD_RECOIL)
        return ((rand() & 255) < ActorCombatProbabilities[GameDifficulty]) * PAD_DOWN;
    if (CurrentActor->motion.action == ACTOR_ACTION_READY_DODGE_FORWARD &&
        CurrentActorThinking->target_distance > 3500)
    {
        CurrentActorThinking->decision_code = -11;
        return PAD_JUMP;
    }
    if (CurrentActor->flags & ACTOR_ATTACK_CONTACT)
        CurrentActorThinking->input_ticks += ACTOR_COMBAT_CONTACT_TICKS;
    if (CurrentActorThinking->phase == ACTOR_MELEE_CHASE)
    {
        input = GetActorChaseInput(3000);
        if (!input || (ActorThinkingFlags & ACTOR_ATTACK_CONTACT))
        {
            CurrentActorThinking->phase = ACTOR_MELEE_ENGAGE;
            CurrentActorThinking->decision_code = 200;
        }
        CurrentActorThinking->input_ticks = 0;
        if (CurrentActorThinking->target_distance > 8000 && ActorFacingAngle < 100)
        {
            if (!(rand() % 20))
            {
                input = (PAD_JUMP | PAD_UP);
                CurrentActorThinking->decision_code = 202;
            }
            else if (!(rand() % 10))
            {
                if (CurrentActorThinking->floor_heights[ACTOR_AHEAD] != TERRAIN_MISSING &&
                    CurrentActorThinking->floor_heights[ACTOR_AHEAD] < 3000)
                    input = GetActorCommandInput(ACTOR_ACTION_READY_DODGE_FORWARD);
                CurrentActorThinking->decision_code = 204;
            }
        }
    }
    else
    {
        CurrentActorThinking->decision_code = 555;
        if (CurrentActorThinking->target_angle > ACTOR_COMBAT_TURN_ANGLE)
            input = PAD_RIGHT;
        else if (CurrentActorThinking->target_angle < -ACTOR_COMBAT_TURN_ANGLE)
            input = PAD_LEFT;
        decision_frame = CurrentActor->motion.count % ACTOR_MELEE_DECISION_FRAMES;
        if (decision_frame)
        {
            input = CurrentActor->pad.buttons & (0xffff & ~PAD_USE_ITEM);
            if (CurrentActorThinking->target_distance < 2000)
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
            else if (ActorFacingAngle < 500 &&
                     GameDifficulty != ACTOR_ITEM_CHOOSER_DISABLED_DIFFICULTY)
                input = ChooseActorCombatItem(ACTOR_COMBAT_ITEM_PROJECTILES);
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
        if (CurrentActorThinking->target_distance < 2000)
        {
            if (ActorFacingAngle < 200)
            {
                if ((CurrentActorThinking->input_ticks >
                         GameDifficulty * ACTOR_COMBAT_WAIT_PER_DIFFICULTY ||
                     (GameDifficulty < GAME_DIFFICULTY_NORMAL && abs(CurrentActorThinking->player_angle) > 512)) &&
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
                if (CurrentActor->health < (CurrentActor->max_health >> 1) &&
                    (rand() & 255) < ActorCombatProbabilities[GameDifficulty])
                {
                    input = ChooseActorCombatItem(ACTOR_COMBAT_ITEM_BOMBS);
                    if (input)
                        goto finish;
                    if (CurrentActor->kind == ACTOR_KIND_GARAN && !(rand() & 3))
                    {
                        ChangeCurrentActorAction(ACTOR_ACTION_TAUNT, 1);
                        input &= PAD_HORIZONTAL;
                    }
                    else
                        input |= PAD_ATTACK;
                }
                else if (CurrentActor->target->state == ACTOR_STATE_ATTACK &&
                         abs(CurrentActorThinking->player_angle) < 512)
                    goto guard;
                else if (CurrentActorThinking->input_ticks >
                         GameDifficulty * ACTOR_COMBAT_WAIT_PER_DIFFICULTY &&
                         (rand() & 255) < ActorCombatProbabilities[GameDifficulty])
                {
                    CurrentActorThinking->decision_code = 10;
                    if (!(rand() & 3))
                        input = (PAD_ATTACK | PAD_UP | PAD_DOWN);
                    else
                        input |= PAD_ATTACK;
                }
            }
            else if (CurrentActor->kind == ACTOR_KIND_URANO ||
                     (CurrentActor->kind == ACTOR_KIND_TAHAI &&
                      CurrentActorThinking->target_distance < 1000))
                input = (PAD_ATTACK | PAD_UP | PAD_DOWN);
            else if (abs(CurrentActorThinking->player_angle) < 512)
                input = PAD_UP;
            else
                input = CurrentActorThinking->target_angle > 0 ? PAD_RIGHT : PAD_LEFT;
        }
        else if (CurrentActorThinking->target_distance < 3000)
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
                        input = PAD_ATTACK;
                    if (CurrentActor->kind == ACTOR_KIND_MOTOHIDE)
                        input = (PAD_ATTACK | PAD_UP | PAD_DOWN);
                }
                else if (CurrentActor->target->state == ACTOR_STATE_ATTACK &&
                         abs(CurrentActorThinking->player_angle) < 512)
                {
                guard:
                    if ((rand() & 255) < ActorCombatProbabilities[GameDifficulty])
                        input |= PAD_DOWN;
                }
                else if (rand() & 3)
                    input = PAD_UP;
            }
            else
                input = CurrentActorThinking->target_angle > 0 ? PAD_RIGHT : PAD_LEFT;
        }
        else
        {
            if (CurrentActor->kind == ACTOR_KIND_GARAN && ActorFacingAngle < 512 && !(rand() & 3))
            {
                ChangeCurrentActorAction(ACTOR_ACTION_TAUNT, 1);
                return input;
            }
            if (CurrentActor->kind == ACTOR_KIND_MOTOHIDE && ActorFacingAngle < 512 && !(rand() & 3))
                input = (PAD_ATTACK | PAD_UP | PAD_DOWN);
            else if (CurrentActorThinking->target_distance > 3900 && ActorFacingAngle < 500)
            {
                if (abs(CurrentActorThinking->player_angle) < 200 && !(rand() & 3))
                    ChangeCurrentActorAction(ACTOR_ACTION_TAUNT, 1);
                else if (rand() & 1)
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
                else if (CurrentActor->inventory[ITEM_SHURIKEN])
                    input = GetActorItemInput(ITEM_SHURIKEN);
                else if (CurrentActor->inventory[ITEM_GRENADE])
                    input = GetActorItemInput(ITEM_GRENADE);
                else if (CurrentActor->inventory[ITEM_SMOKE_BOMB])
                    input = GetActorItemInput(ITEM_SMOKE_BOMB);
                else if (CurrentActor->inventory[ITEM_POISON_DART])
                    input = GetActorItemInput(ITEM_POISON_DART);
                CurrentActorThinking->decision_code = 31;
            }
            else
            {
                if ((rand() & 1) && ActorFacingAngle < 500)
                    input = ChooseActorCombatItem(ACTOR_COMBAT_ITEM_BOMBS);
                if (!(input & PAD_USE_ITEM))
                {
                    if (!(rand() % (GameDifficulty + 1)) && (ActorPlayerInput & PAD_ATTACK) &&
                        ActorFacingAngle < 800)
                        input |= PAD_DOWN;
                    else
                        input |= PAD_UP;
                }
                CurrentActorThinking->decision_code = 30;
            }
        }
    }
finish:
    return input;
}
