#include "actor_ai.h"

int rand(void);

enum GuardHomeBehavior {
    GUARD_HOME_RETURN = 0,
    GUARD_HOME_FIGHT = 1
};

short ThinkActorGuardHome(void)
{
    short input = 0;
    int x, z, distance;

    if (CurrentActorThinking->target_distance < 10000 && ActorVisibility != ACTOR_SIGHT_LOST)
        ActorVisibility = ACTOR_SIGHT_UNCHANGED;
    if (CurrentActor->state == ACTOR_STATE_ITEM)
        return input;
    if (CurrentActor->state == ACTOR_STATE_ATTACK)
        return GetActorComboInput(4000, 500);
    if ((CurrentActor->weapon->kind >> WEAPON_CATEGORY_SHIFT) == WEAPON_CATEGORY_RANGED)
        return ThinkActorCombat();
    x = CurrentActor->home.vx - CurrentActorPosition->vx;
    z = CurrentActor->home.vz - CurrentActorPosition->vz;
    distance = SquareRoot0(x * x + z * z);
    if (CurrentActorThinking->behavior == GUARD_HOME_RETURN)
    {
        if (CurrentActor->flags & ACTOR_ATTACK_CONTACT)
            CurrentActorThinking->behavior = GUARD_HOME_FIGHT;
        if (distance < 2000)
        {
            if (CurrentActor->motion.count & 7)
                input = CurrentActor->pad.buttons;
            else if (CurrentActorThinking->target_angle > 300)
                input = PAD_RIGHT;
            else if (CurrentActorThinking->target_angle < -300)
                input = PAD_LEFT;
            else if (!(rand() % 20))
            {
                ChangeCurrentActorAction(ACTOR_ACTION_TAUNT, 1);
                CurrentActorThinking->behavior = GUARD_HOME_FIGHT;
                return input;
            }
            if (CurrentActorThinking->target_distance < 5000)
            {
                if (ActorFacingAngle < 100)
                    input |= PAD_ATTACK;
                CurrentActorThinking->behavior = GUARD_HOME_FIGHT;
            }
        }
        else
        {
            input = GetActorMovementInput(x, z);
            if ((input & PAD_UP) && !(CurrentActor->flags & ACTOR_IN_WATER) &&
                CurrentActorThinking->floor_heights[ACTOR_AHEAD] != TERRAIN_MISSING &&
                ((CurrentActorThinking->floor_materials[ACTOR_AHEAD] & TERRAIN_CLASS_MASK) ||
                 CurrentActorThinking->floor_heights[ACTOR_AHEAD] > 4000))
                CurrentActorThinking->behavior = GUARD_HOME_FIGHT;
            if (CurrentActor->flags & ACTOR_TERRAIN_BLOCKED)
                CurrentActorThinking->behavior = GUARD_HOME_FIGHT;
            if (!CurrentActor->motion.count && CurrentActorThinking->target_distance < 3000 &&
                ActorFacingAngle < 1000)
                input |= PAD_ATTACK;
        }
    }
    else
    {
        input = ActorCombatPrograms[CurrentActor->weapon->kind >> WEAPON_CATEGORY_SHIFT]();
        if (CurrentActorThinking->target_distance < 4000)
        {
            /* The byte wraps after 256 qualifying updates, not elapsed ticks. */
            CurrentActorThinking->pause_ticks++;
            if (!CurrentActorThinking->pause_ticks && distance > 4000)
                CurrentActorThinking->behavior = GUARD_HOME_RETURN;
        }
    }
    if (CurrentActor->pad.buttons & PAD_ATTACK)
        input &= (0xffff & ~PAD_ATTACK);
    return input;
}
