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
    if (actor->motion.action == 0x707)
        return 0;
    if (!(rand() % 18000) && actor->health > 0)
    {
        ChangeCurrentActorAction(0x707, 1);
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
    if (patrol->wait-- > 0)
        return 0;

    if (distance > 500)
    {
        input = 0x10;
        angle = GetDirection(x, z, CurrentActor->rotation->vy);
        if ((short)angle > CurrentActor->turn)
            input |= 0x20;
        else if ((short)angle < -CurrentActor->turn)
            input |= 0x80;
        if (abs((short)angle) > 300)
            input &= 0xa0;
        if ((CurrentActor->flags & 0x48000) && (input & 0xa0) &&
            !(CurrentActor->flags & ACTOR_PLAYER_CONTACT))
        {
            CurrentActorThinking->forced_input = 600 / CurrentActor->turn |
                                                 ((rand() & 1) ? 0x200000 : 0x800000);
            input = 0;
        }
        if ((input & 0x10) && distance > 3000 && !(CurrentActor->flags & ACTOR_IN_WATER) &&
            CurrentActorThinking->floor_heights[ACTOR_AHEAD] != 0x80000000 &&
            ((CurrentActorThinking->floor_materials[ACTOR_AHEAD] & 0xf00) ||
             CurrentActorThinking->floor_heights[ACTOR_AHEAD] > 4000))
        {
            if (!(input & 0xa0))
            {
                input = 0x80;
                if (rand() & 1)
                    input = 0x20;
            }
            CurrentActorThinking->forced_input = ((input & 0xa0) << 16) |
                                                 (1100 / CurrentActor->turn);
        }
    }
    else
    {
        index = patrol->index;
        patrol->index++;
        if (patrol->points[index].wait)
        {
            if (patrol->points[index].turn == 1)
            {
                CurrentActorThinking->input_ticks = 1024 / CurrentActor->turn + 1;
                input = 0x80;
            }
            else if (patrol->points[index].turn == 2)
            {
                CurrentActorThinking->input_ticks = 1024 / CurrentActor->turn + 1;
                input = 0x20;
            }
            else if (patrol->points[index].turn == 4)
            {
                CurrentActorThinking->input_ticks = 2048 / CurrentActor->turn + 1;
                input = 0x20;
            }
            else
                CurrentActorThinking->input_ticks = 0;
            if (patrol->points[index].wait == -1)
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
