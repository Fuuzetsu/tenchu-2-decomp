#include "actor_ai.h"

int rand(void);
int abs(int value);

enum FlankBehavior {
    FLANK_CIRCLE = 0,
    FLANK_FIGHT = 1
};

short ThinkActorFlank(void)
{
    short input = 0;

    if (CurrentActorThinking->target_distance < 10000 && ActorVisibility != ACTOR_SIGHT_LOST)
        ActorVisibility = ACTOR_SIGHT_UNCHANGED;
    if (CurrentActor->state == ACTOR_STATE_ITEM)
        return input;
    if (CurrentActor->state == ACTOR_STATE_ATTACK)
    {
        CurrentActorThinking->chase_offset.vx = 0;
        CurrentActorThinking->chase_offset.vy = 0;
        CurrentActorThinking->chase_offset.vz = 0;
        CurrentActorThinking->behavior = FLANK_CIRCLE;
        return GetActorComboInput(3000, 1300);
    }
    if (CurrentActorThinking->behavior == FLANK_CIRCLE)
    {
        if (CurrentActorThinking->target_distance < 4000)
        {
            input = PAD_UP;
            if (ActorFacingAngle < 512)
            {
                input = CurrentActorThinking->target_angle > 0 ? PAD_LEFT : PAD_RIGHT;
                if (CurrentActorThinking->target_distance < 2000 &&
                    CurrentActor->target->state == ACTOR_STATE_ATTACK)
                {
                    if ((rand() & 255) < ActorCombatProbabilities[GameDifficulty])
                        input |= PAD_DOWN;
                }
            }
            if ((CurrentActor->flags & ACTOR_TERRAIN_BLOCKED) ||
                abs(CurrentActorThinking->player_angle) > 1024)
                CurrentActorThinking->behavior = FLANK_FIGHT;
        }
        else
            CurrentActorThinking->behavior = FLANK_FIGHT;
    }
    else
    {
        input = ActorCombatPrograms[CurrentActor->weapon->kind >> WEAPON_CATEGORY_SHIFT]();
        if (!(input & PAD_ATTACK))
        {
            if (CurrentActor->state != ACTOR_STATE_ATTACK)
                CurrentActorThinking->input_ticks += CurrentActorThinking->input_ticks != ACTOR_COMBAT_COUNTER_MAX;
        }
        else
            CurrentActorThinking->input_ticks = 0;
    }
    if (CurrentActor->pad.buttons & PAD_ATTACK)
        input &= (0xffff & ~PAD_ATTACK);
    return input;
}
