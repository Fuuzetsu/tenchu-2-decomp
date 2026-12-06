#include "actor_ai.h"

int rand(void);
int abs(int value);

short GetActorPatrolInput(Actor *actor)
{
    ActorPatrol *patrol = &actor->thinking.patrol;
    ActorWaypoint *point;
    short input = 0;
    int x, z, distance;
    unsigned short angle;
    short index;

    if (!patrol->points)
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
    if (abs(x) < 32767 && abs(z) < 32767)
        distance = SquareRoot0(x * x + z * z);
    else
        distance = 32767;
    if (CurrentActorThinking->input_ticks)
    {
        CurrentActorThinking->input_ticks--;
        return (short)CurrentActor->pad.buttons;
    }
    /* The wait is decremented even at zero; route arrival supplies the next
     * wait or explicitly resets the loop at its -1 marker. */
    if (patrol->wait-- > 0)
        return 0;

    if (distance > ACTOR_PATROL_ARRIVAL_RANGE)
    {
        input = PAD_UP;
        angle = GetDirection(x, z, CurrentActor->rotation->vy);
        if ((short)angle > CurrentActor->turn)
            input |= PAD_RIGHT;
        else if ((short)angle < -CurrentActor->turn)
            input |= PAD_LEFT;
        if (abs((short)angle) > ACTOR_PATROL_FORWARD_CONE)
            input &= PAD_HORIZONTAL;
        if ((CurrentActor->flags & (ACTOR_SOLID_CONTACT | ACTOR_TERRAIN_BLOCKED)) && (input & PAD_HORIZONTAL) &&
            !(CurrentActor->flags & ACTOR_PLAYER_CONTACT))
        {
            CurrentActorThinking->forced_input = ACTOR_PATROL_OBSTACLE_TURN / CurrentActor->turn |
                                                 ((rand() & 1) ? (PAD_RIGHT << 16) : (PAD_LEFT << 16));
            input = 0;
        }
        if ((input & PAD_UP) && distance > 3000 && !(CurrentActor->flags & ACTOR_IN_WATER) &&
            CurrentActorThinking->floor_heights[ACTOR_AHEAD] != TERRAIN_MISSING &&
            ((CurrentActorThinking->floor_materials[ACTOR_AHEAD] & TERRAIN_CLASS_MASK) ||
             CurrentActorThinking->floor_heights[ACTOR_AHEAD] > 4000))
        {
            if (!(input & PAD_HORIZONTAL))
            {
                input = PAD_LEFT;
                if (rand() & 1)
                    input = PAD_RIGHT;
            }
            CurrentActorThinking->forced_input = ((input & PAD_HORIZONTAL) << 16) |
                                                 (1100 / CurrentActor->turn);
        }
    }
    else
    {
        index = patrol->index;
        patrol->index++;
        if (patrol->points[index].wait)
        {
            if (patrol->points[index].action.turn == ACTOR_PATROL_TURN_LEFT)
            {
                CurrentActorThinking->input_ticks = 1024 / CurrentActor->turn + 1;
                input = PAD_LEFT;
            }
            else if (patrol->points[index].action.turn == ACTOR_PATROL_TURN_RIGHT)
            {
                CurrentActorThinking->input_ticks = 1024 / CurrentActor->turn + 1;
                input = PAD_RIGHT;
            }
            else if (patrol->points[index].action.turn == ACTOR_PATROL_TURN_AROUND)
            {
                CurrentActorThinking->input_ticks = 2048 / CurrentActor->turn + 1;
                input = PAD_RIGHT;
            }
            else
                CurrentActorThinking->input_ticks = 0;
            if (patrol->points[index].wait == ACTOR_PATROL_END)
            {
                patrol->wait = 0;
                patrol->index = 0;
            }
            else
                patrol->wait = patrol->points[index].wait;
        }
    }
    return input;
}
