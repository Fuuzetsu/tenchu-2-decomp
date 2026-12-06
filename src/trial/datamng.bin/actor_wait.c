#include "trial_ai.h"

int rand(void);
int abs(int value);

short ThinkActorWait(void)
{
    short input = 0;
    /* The original search snapshot narrows to a signed halfword before any
     * publication back to the full flag word. */
    short flags = ActorThinkingFlags & (0xffff & ~(ACTOR_AWARENESS_MASK | ACTOR_ALERT_MARKER));

    if (ActorAlertTimer)
    {
        CurrentActorThinking->pause_ticks = 0;
        if (ActorVisibility == ACTOR_SIGHT_RECOGNIZED)
            ActorThinkingFlags = (short)(flags | ACTOR_AWARENESS_COMBAT);
        if (CurrentActorThinking->input_ticks)
        {
            input = CurrentActor->pad.buttons;
            CurrentActorThinking->input_ticks--;
        }
        else if (!CurrentActor->pad.buttons)
        {
            if (CurrentActorThinking->target_distance > ACTOR_SEARCH_FAR_DISTANCE)
            {
                if (CurrentActor->motion.loop > 0)
                {
                    input = rand() & 1 ? PAD_RIGHT : PAD_LEFT;
                    CurrentActorThinking->input_ticks = 1024 / CurrentActor->turn + 1;
                }
            }
            else if (!(CurrentActor->flags & ACTOR_VISIBLE))
            {
                ActorFacingAngle = 0;
                CurrentActor->rotation->vy += CurrentActorThinking->target_angle;
                CurrentActorThinking->target_angle = 0;
            }
            else if (CurrentActor->motion.loop > 0)
            {
                if (abs(CurrentActorThinking->target_angle) > ACTOR_SEARCH_TURN_ANGLE && (rand() & 1))
                {
                    input = CurrentActorThinking->target_angle > 0 ? PAD_RIGHT : PAD_LEFT;
                    CurrentActorThinking->input_ticks =
                        abs(CurrentActorThinking->target_angle) / CurrentActor->turn + 1;
                }
                else
                {
                    input = CurrentActorThinking->target_angle > 0 ? PAD_RIGHT : PAD_LEFT;
                    CurrentActorThinking->input_ticks = 1024 / CurrentActor->turn + 1;
                }
                if (CurrentActorThinking->target_distance < ACTOR_SEARCH_NEAR_DISTANCE && (rand() & 1))
                {
                    input = PAD_UP;
                    CurrentActorThinking->input_ticks = ACTOR_SEARCH_ADVANCE_TICKS;
                }
            }
        }
        return input;
    }
    else
    {
        if (CurrentActorThinking->functions[ACTOR_AWARENESS_SEARCH] == ThinkActorWait)
        {
            input = GetActorMovementInput(0, 0) & PAD_HORIZONTAL;
            if (CurrentActorThinking->pause_ticks++ < ACTOR_SEARCH_FOCUS_TICKS)
            {
                if (input)
                    return input;
            }
            else
                CurrentActorThinking->pause_ticks = ACTOR_SEARCH_FOCUS_TICKS;
        }
        switch (ActorVisibility)
        {
        case ACTOR_SIGHT_LOST:
        case ACTOR_SIGHT_UNSEEN:
            ActorThinkingFlags = flags;
            if (CurrentActor->flags & ACTOR_WEAPON_DRAWN)
                ChangeCurrentActorAction(ACTOR_ACTION_SHEATHE_WEAPON, 1);
            CurrentActorThinking->input_ticks = CurrentActorThinking->pause_ticks =
                CurrentActorThinking->behavior = CurrentActorThinking->phase = 0;
            {
                ActorThinking *thinking = CurrentActorThinking;
                thinking->idle_wait = 0;
                thinking->chase_offset.vx = 0;
                thinking->chase_offset.vy = 0;
                thinking->chase_offset.vz = 0;
            }
            if (((TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) == TRIAL_OBJECTIVE_ESCORT ||
                 (TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) == TRIAL_OBJECTIVE_PROTECT) &&
                (CurrentActor->kind & ACTOR_KIND_GROUP_MASK) != ACTOR_KIND_GROUP_CIVILIAN)
                CurrentActor->target = Actors[1];
            break;
        case ACTOR_SIGHT_RECOGNIZED:
            ActorThinkingFlags = (short)(flags | ACTOR_AWARENESS_COMBAT);
            break;
        case ACTOR_SIGHT_NOTICED:
        {
            ActorThinking *thinking;

            ActorThinkingFlags = (short)(flags | ACTOR_AWARENESS_SUSPICIOUS);
            if (CurrentActor->flags & ACTOR_WEAPON_DRAWN)
                ChangeCurrentActorAction(ACTOR_ACTION_SHEATHE_WEAPON, 1);
            CurrentActorThinking->input_ticks = CurrentActorThinking->pause_ticks =
                CurrentActorThinking->behavior = CurrentActorThinking->phase = 0;
            thinking = CurrentActorThinking;
            thinking->idle_wait = 0;
            thinking->chase_offset.vx = 0;
            thinking->chase_offset.vy = 0;
            thinking->chase_offset.vz = 0;
            break;
        }
        default:
            break;
        }
        return 0;
    }
}
