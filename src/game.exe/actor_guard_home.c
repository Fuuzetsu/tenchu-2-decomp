#include "actor_ai.h"

int rand(void);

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
    if ((CurrentActor->weapon->kind >> 12) == 4)
        return ThinkActorCombat();
    x = CurrentActor->home.vx - CurrentActorPosition->vx;
    z = CurrentActor->home.vz - CurrentActorPosition->vz;
    distance = SquareRoot0(x * x + z * z);
    if (!CurrentActorThinking->behavior)
    {
        if (CurrentActor->flags & ACTOR_ATTACK_CONTACT)
            CurrentActorThinking->behavior = 1;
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
                CurrentActorThinking->behavior = 1;
                return input;
            }
            if (CurrentActorThinking->target_distance < 5000)
            {
                if (ActorFacingAngle < 100)
                    input |= PAD_ATTACK;
                CurrentActorThinking->behavior = 1;
            }
        }
        else
        {
            input = GetActorMovementInput(x, z);
            if ((input & PAD_UP) && !(CurrentActor->flags & ACTOR_IN_WATER) &&
                CurrentActorThinking->floor_heights[ACTOR_AHEAD] != (int)0x80000000 &&
                ((CurrentActorThinking->floor_materials[ACTOR_AHEAD] & TERRAIN_CLASS_MASK) ||
                 CurrentActorThinking->floor_heights[ACTOR_AHEAD] > 4000))
                CurrentActorThinking->behavior = 1;
            if (CurrentActor->flags & ACTOR_TERRAIN_BLOCKED)
                CurrentActorThinking->behavior = 1;
            if (!CurrentActor->motion.count && CurrentActorThinking->target_distance < 3000 &&
                ActorFacingAngle < 1000)
                input |= PAD_ATTACK;
        }
    }
    else
    {
        input = ActorCombatPrograms[CurrentActor->weapon->kind >> 12]();
        if (CurrentActorThinking->target_distance < 4000)
        {
            CurrentActorThinking->pause_ticks++;
            if (!CurrentActorThinking->pause_ticks && distance > 4000)
                CurrentActorThinking->behavior = 0;
        }
    }
    if (CurrentActor->pad.buttons & PAD_ATTACK)
        input &= (0xffff & ~PAD_ATTACK);
    return input;
}
