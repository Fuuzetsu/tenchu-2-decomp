#include "actor_ai.h"

int rand(void);
int abs(int value);

enum ApproachBurningTargetPhase {
    APPROACH_CHASE_BURNING_TARGET = 0,
    APPROACH_HOLD_NEAR_BURNING_TARGET = 1
};

short ThinkActorApproach(void)
{
    short input = 0;
    short category = (CurrentActor->weapon->kind & WEAPON_CATEGORY_MASK) >> WEAPON_CATEGORY_SHIFT;
    short close_range;

    if (CurrentActor->state == ACTOR_STATE_ITEM)
        return 0;
    CurrentActorThinking->decision_code = 0;
    if (CurrentActor->state == ACTOR_STATE_ATTACK)
    {
        if (category != WEAPON_CATEGORY_RANGED)
            input = GetActorComboInput(3000, 1200);
        else
            input = GetActorComboInput(20000, 500);
        CurrentActorThinking->decision_code = 10;
        return input;
    }
    if (ActorVisibility != ACTOR_SIGHT_LOST)
    {
        if (category == WEAPON_CATEGORY_RANGED && CurrentActorThinking->target_distance < 14000)
            ActorVisibility = ACTOR_SIGHT_UNCHANGED;
        else if (CurrentActorThinking->target_distance < 10000)
            ActorVisibility = ACTOR_SIGHT_UNCHANGED;
    }
    if (CurrentActor->target->flags & ACTOR_BURNING)
    {
        if (CurrentActorThinking->phase == APPROACH_CHASE_BURNING_TARGET)
        {
            input = GetActorChaseInput(ActorCombatRanges[ACTOR_COMBAT_APPROACH_RANGE][category] - 200);
            if (input && !(ActorThinkingFlags & ACTOR_ATTACK_CONTACT))
                return input;
            CurrentActorThinking->phase = APPROACH_HOLD_NEAR_BURNING_TARGET;
        }
    }
    else
        CurrentActorThinking->phase = APPROACH_CHASE_BURNING_TARGET;
    if (CurrentActorThinking->target_angle > ACTOR_COMBAT_TURN_ANGLE)
        input = PAD_RIGHT;
    else if (CurrentActorThinking->target_angle < -ACTOR_COMBAT_TURN_ANGLE)
        input = PAD_LEFT;
    close_range = category != WEAPON_CATEGORY_RANGED ? ActorCombatRanges[ACTOR_COMBAT_CLOSE_RANGE][category] : 4000;
    if (CurrentActorThinking->target_distance < close_range ||
        CurrentActorThinking->target_distance < ActorCombatRanges[ACTOR_COMBAT_APPROACH_RANGE][category] ||
        CurrentActorThinking->target_distance < 2000)
    {
        if (ActorFacingAngle < 200)
        {
            if ((rand() & 255) < ActorCombatProbabilities[GameDifficulty] && !(rand() & 3))
            {
                input = PAD_ATTACK;
                CurrentActorThinking->decision_code = 10;
                if (!(rand() & 3))
                    input = (PAD_ATTACK | PAD_UP | PAD_DOWN);
            }
            else
                goto defend;
        }
        else if (ActorFacingAngle < 512)
        {
        defend:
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
                if (!input)
                {
                    if (CurrentActor->kind == ACTOR_KIND_GARAN && !(rand() & 3))
                    {
                        ChangeCurrentActorAction(ACTOR_ACTION_TAUNT, 1);
                        input &= PAD_HORIZONTAL;
                    }
                    else
                        input |= PAD_ATTACK;
                }
            }
            else if (CurrentActor->target->state == ACTOR_STATE_ATTACK &&
                     abs(CurrentActorThinking->player_angle) < 512)
            {
            guard:
                if ((rand() & 255) < ActorCombatProbabilities[GameDifficulty])
                    input |= PAD_DOWN;
            }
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
    else if (rand() & 1)
    {
        if (ActorFacingAngle < 400 && !(CurrentActorMotion->count & 7))
        {
            if (CurrentActorThinking->target_distance < ActorCombatRanges[ACTOR_COMBAT_APPROACH_RANGE][category] + 1000 &&
                CurrentActorMotion->loop > 2)
                input |= ChooseActorCombatItem(ACTOR_COMBAT_ITEM_BOMBS);
            else if ((CurrentActorThinking->target_distance > ActorCombatRanges[ACTOR_COMBAT_APPROACH_RANGE][category] + 800 ||
                      abs(CurrentActorThinking->player_angle) > 1400) &&
                     !(ActorPlayerInput & PAD_ATTACK) && CurrentActorMotion->loop >= 3)
                input |= ChooseActorCombatItem(ACTOR_COMBAT_ITEM_PROJECTILES);
        }
        else if (ActorFacingAngle > 1200 && !(ActorPlayerInput & (PAD_ATTACK | PAD_JUMP | PAD_SPECIAL | PAD_USE_ITEM)) &&
                 !(CurrentActor->motion.count & 7))
        {
            input = GetActorItemInput(ITEM_CALTROPS);
            CurrentActorThinking->decision_code = 44;
        }
    }
    if (category == WEAPON_CATEGORY_RANGED && (input & PAD_ATTACK))
    {
        CurrentActorRotation->vy += CurrentActorThinking->target_angle;
        CurrentActorThinking->target_angle = 0;
    }
    if ((!CurrentActor->motion.count && !(rand() & 31) && !input) || CurrentActor->motion.loop > 5)
        ChangeCurrentActorAction(ACTOR_ACTION_TAUNT, 1);
    if (CurrentActor->pad.buttons & PAD_ATTACK)
        input &= (0xffff & ~PAD_ATTACK);
    return input;
}
