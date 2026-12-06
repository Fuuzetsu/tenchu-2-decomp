#include "trial_ai.h"

int rand(void);
int abs(int value);

short GetActorPatrolInput(Actor *actor)
{
    TrialActorPatrol *patrol = (TrialActorPatrol *)&actor->thinking.patrol;
    TrialActorWaypoint *point;
    short input = 0;
    int x, z, distance;
    unsigned short angle;
    short index;

    if (!patrol->points)
        return 0;
    if (actor->thinking.forced_input)
        return 0;
    if (actor->motion.action == ACTOR_ACTION_IDLE_GESTURE)
        return 0;
    if (!(rand() % ACTOR_PATROL_GESTURE_ODDS) && actor->health > 0)
    {
        ChangeCurrentActorAction(ACTOR_ACTION_IDLE_GESTURE, 1);
        return 0;
    }

    point = patrol->points + patrol->index;
    x = point->x - actor->position->vx;
    z = point->z - actor->position->vz;
    /* The trial retains both calls for coordinates inside this range. */
    if (abs(x) < 32767 && abs(z) < 32767)
        SquareRoot0(x * x + z * z);
    distance = SquareRoot0(x * x + z * z);
    if (CurrentActorThinking->input_ticks)
    {
        CurrentActorThinking->input_ticks--;
        if (!CurrentActorThinking->input_ticks)
            CurrentActor->motion.loop = 0;
        return (short)CurrentActor->pad.buttons;
    }
    /* Unlike GAME's tick delay, TRIAL waits for animation loop counts after
     * its turn completes. Both counters retain their byte-sized storage. */
    if (CurrentActorThinking->pause_ticks)
    {
        if (CurrentActor->motion.loop >= CurrentActorThinking->pause_ticks)
            CurrentActorThinking->pause_ticks = 0;
        return 0;
    }

    if (distance > ACTOR_PATROL_ARRIVAL_RANGE)
    {
        input = PAD_UP;
        angle = GetDirection(x, z, actor->rotation->vy);
        if ((short)angle > actor->turn)
            input |= PAD_RIGHT;
        else if ((short)angle < -actor->turn)
            input |= PAD_LEFT;
        if (abs((short)angle) > ACTOR_PATROL_FORWARD_CONE)
            input &= PAD_HORIZONTAL;
        if ((ActorThinkingFlags & (ACTOR_SOLID_CONTACT | ACTOR_TERRAIN_BLOCKED)) ||
            (abs(actor->thinking.floor_heights[ACTOR_AHEAD]) > 5000 &&
             actor->thinking.floor_heights[ACTOR_AHEAD] != TERRAIN_MISSING && (input & PAD_UP)) ||
            ((actor->thinking.floor_materials[ACTOR_AHEAD] & (TERRAIN_BLOCKER | TERRAIN_WATER)) &&
             distance > 3000 && (input & PAD_UP)))
        {
            if (actor->thinking.floor_heights[ACTOR_LEFT] != TERRAIN_MISSING &&
                !(actor->thinking.floor_materials[ACTOR_LEFT] & (TERRAIN_BLOCKER | TERRAIN_WATER)))
                CurrentActorThinking->forced_input = ACTOR_PATROL_OBSTACLE_TURN / actor->turn | (PAD_LEFT << 16);
            else if (actor->thinking.floor_heights[ACTOR_RIGHT] != TERRAIN_MISSING &&
                     !(actor->thinking.floor_materials[ACTOR_RIGHT] & (TERRAIN_BLOCKER | TERRAIN_WATER)))
                CurrentActorThinking->forced_input = ACTOR_PATROL_OBSTACLE_TURN / actor->turn | (PAD_RIGHT << 16);
        }
    }
    else
    {
        input = CurrentActor->pad.buttons;
        index = patrol->index;
        if (patrol->step < 0 && !patrol->index)
        {
            patrol->step = 1;
            patrol->index++;
        }
        else if (patrol->points[patrol->index + 1].wait == ACTOR_PATROL_END)
        {
            if (patrol->points[0].x == patrol->points[patrol->index].x &&
                patrol->points[0].z == patrol->points[patrol->index].z)
            {
                patrol->step = 1;
                patrol->index = 0;
            }
            else
            {
                patrol->step = -1;
                patrol->index--;
            }
        }
        else
            patrol->index += patrol->step;
        if (patrol->points[index].wait > 0)
        {
            short difference = TrialPatrolAngles[patrol->points[index].direction] -
                               actor->rotation->vy;

            difference &= 0xfff;

            if (difference <= 2048)
            {
                CurrentActorThinking->input_ticks = difference / CurrentActor->turn + 1;
                input = PAD_RIGHT;
            }
            else
            {
                CurrentActorThinking->input_ticks = (4096 - difference) / CurrentActor->turn + 1;
                input = PAD_LEFT;
            }
            CurrentActorThinking->pause_ticks = patrol->points[index].wait;
            CurrentActor->motion.loop = 0;
        }
        else
            CurrentActorThinking->input_ticks = CurrentActorThinking->pause_ticks = 0;
    }
    return input;
}
