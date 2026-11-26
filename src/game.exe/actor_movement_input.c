#include "actor_ai.h"
#include "geometry.h"

int abs(int value);

short GetActorMovementInput(int x, int z)
{
    short input = 0;
    unsigned short angle;

    if (!x && !z)
        angle = CurrentActorThinking->target_angle;
    else
        angle = GetDirection(x, z, CurrentActorRotation->vy);
    if ((short)angle > CurrentActor->turn * 2)
        input = 0x20;
    else if ((short)angle < -(CurrentActor->turn * 2))
        input = 0x80;
    if (abs((short)angle) < CurrentActor->turn * 3)
        input |= 0x10;

    if (!(ActorThinkingFlags & ACTOR_AWARENESS_MASK) &&
        (ActorThinkingFlags & (ACTOR_SOLID_CONTACT | ACTOR_TERRAIN_BLOCKED)))
    {
        if (CurrentActorThinking->floor_heights[ACTOR_AHEAD] != 0x80000000)
            return input;
        if (!CurrentActorThinking->forced_input)
        {
            if ((input & 0x20) && CurrentActorThinking->floor_heights[ACTOR_RIGHT] != 0x80000000)
                CurrentActorThinking->forced_input = (600 / CurrentActor->turn + 1) | 0x200000;
            else if ((input & 0x80) && CurrentActorThinking->floor_heights[ACTOR_LEFT] != 0x80000000)
                CurrentActorThinking->forced_input = (600 / CurrentActor->turn + 1) | 0x800000;
            else
                input = 0;
        }
    }
    return input;
}
