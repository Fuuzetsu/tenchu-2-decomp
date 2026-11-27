#include "actor_ai.h"

int rand(void);

enum VictoryPhase {
    VICTORY_DELAY,
    VICTORY_ANIMATE,
    VICTORY_SHEATHE,
    VICTORY_FINISHED
};

enum { VICTORY_BEHAVIOR = 100 };

short ThinkActorVictory(void)
{
    short input = 0;

    if (CurrentActor->health > 0)
    {
        if (CurrentActorThinking->behavior != VICTORY_BEHAVIOR)
        {
            CurrentActorThinking->input_ticks = CurrentActorThinking->pause_ticks = 0;
            CurrentActorThinking->behavior = VICTORY_BEHAVIOR;
            CurrentActorThinking->phase = VICTORY_DELAY;
            CurrentActorThinking->input_ticks = rand() % 50 + 10;
        }
        else if (CurrentActorThinking->phase == VICTORY_DELAY)
        {
            if (--CurrentActorThinking->input_ticks)
                return input;
            CurrentActorThinking->phase = VICTORY_ANIMATE;
        }
        else if (CurrentActorThinking->phase == VICTORY_ANIMATE)
        {
            if ((int)(CurrentActor->flags & ACTOR_AWARENESS_MASK) > ACTOR_AWARENESS_SUSPICIOUS)
                ChangeCurrentActorAction(ACTOR_ACTION_TAUNT, 1);
            CurrentActorThinking->phase = VICTORY_SHEATHE;
        }
        else if (CurrentActorThinking->phase == VICTORY_SHEATHE)
        {
            if (CurrentActor->state == ACTOR_STATE_TRANSITION)
                return input;
            if (CurrentActor->flags & ACTOR_WEAPON_DRAWN)
            {
                ChangeCurrentActorAction(ACTOR_ACTION_SHEATHE_WEAPON, 1);
                CurrentActorThinking->phase = VICTORY_FINISHED;
            }
        }
    }
    return input;
}
