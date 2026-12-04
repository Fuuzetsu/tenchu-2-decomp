#include "actor_ai.h"

int rand(void);
int abs(int value);

enum WanderPhase {
    WANDER_CHOOSE_DESTINATION,
    WANDER_WALK,
    WANDER_WAIT
};

enum {
    WANDER_DESTINATION_SPAN = 8000,
    WANDER_HOME_RADIUS = 4000,
    WANDER_ARRIVAL_TOLERANCE = 1000,
    WANDER_PAUSE_TICKS = 120,
    WANDER_OBSTACLE_TURN = 700
};

short ThinkActorWander(void)
{
    short input = 0;
    int x, z;

    if (CurrentActorThinking->forced_input || CurrentActor->motion.action == ACTOR_ACTION_IDLE_GESTURE)
        return 0;
    CurrentActorThinking->decision_code = 0;
    if (CurrentActorThinking->phase == WANDER_CHOOSE_DESTINATION)
    {
        CurrentActor->destination.vx = CurrentActor->home.vx + rand() % WANDER_DESTINATION_SPAN - WANDER_HOME_RADIUS;
        CurrentActor->destination.vz = CurrentActor->home.vz + rand() % WANDER_DESTINATION_SPAN - WANDER_HOME_RADIUS;
        CurrentActor->destination.vy = CurrentActor->home.vy;
        CurrentActorThinking->phase = WANDER_WALK;
        CurrentActorThinking->pause_ticks = 0;
        CurrentActorThinking->decision_code = 10;
    }
    else if (CurrentActorThinking->phase == WANDER_WALK)
    {
        x = CurrentActor->destination.vx - CurrentActorPosition->vx;
        z = CurrentActor->destination.vz - CurrentActorPosition->vz;
        if (abs(x) < WANDER_ARRIVAL_TOLERANCE && abs(z) < WANDER_ARRIVAL_TOLERANCE)
        {
            CurrentActorThinking->input_ticks = WANDER_PAUSE_TICKS;
            CurrentActorThinking->phase = WANDER_WAIT;
            CurrentActorThinking->decision_code = 20;
        }
        else if (CurrentActor->flags & (ACTOR_SOLID_CONTACT | ACTOR_TERRAIN_BLOCKED))
        {
            CurrentActorThinking->forced_input = WANDER_OBSTACLE_TURN / CurrentActor->turn |
                                                 ((rand() & 1) ? (PAD_RIGHT << 16) : (PAD_LEFT << 16));
            input = 0;
            CurrentActorThinking->input_ticks = WANDER_PAUSE_TICKS;
            CurrentActorThinking->phase = WANDER_WAIT;
            CurrentActorThinking->decision_code = 21;
        }
        else
        {
            input = GetActorMovementInput(x, z);
            /* Only the X-distance arm requires forward input. The Z arm also
             * retains its independent random draw. */
            if (((input & PAD_UP) && abs(x) > WANDER_HOME_RADIUS) ||
                (abs(z) > WANDER_HOME_RADIUS && (rand() & 1)))
            {
                if (!(CurrentActor->flags & ACTOR_IN_WATER) &&
                    CurrentActorThinking->floor_heights[ACTOR_AHEAD] != TERRAIN_MISSING &&
                    ((CurrentActorThinking->floor_materials[ACTOR_AHEAD] & TERRAIN_CLASS_MASK) ||
                     CurrentActorThinking->floor_heights[ACTOR_AHEAD] > 4000))
                {
                    CurrentActorThinking->forced_input = WANDER_OBSTACLE_TURN / CurrentActor->turn |
                                                         ((rand() & 1) ? (PAD_RIGHT << 16) : (PAD_LEFT << 16));
                    input = 0;
                }
            }
            else if (CurrentActorMotion->loop > 3)
            {
                CurrentActorThinking->input_ticks = 15;
                CurrentActorThinking->phase = WANDER_WAIT;
            }
            CurrentActorThinking->decision_code = 22;
        }
    }
    else
    {
        if (CurrentActorThinking->pause_ticks)
        {
            CurrentActorThinking->pause_ticks--;
            input = PAD_RIGHT;
        }
        if (!--CurrentActorThinking->input_ticks)
            CurrentActorThinking->phase = WANDER_CHOOSE_DESTINATION;
        else if (CurrentActorThinking->input_ticks == 62 && CurrentActor->health > 0 &&
                 !(rand() & 31))
            ChangeCurrentActorAction(ACTOR_ACTION_IDLE_GESTURE, 1);
        CurrentActorThinking->decision_code = 30;
    }
    return input;
}
