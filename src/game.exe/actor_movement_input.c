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
        input = PAD_RIGHT;
    else if ((short)angle < -(CurrentActor->turn * 2))
        input = PAD_LEFT;
    if (abs((short)angle) < CurrentActor->turn * 3)
        input |= PAD_UP;

    if (!(ActorThinkingFlags & ACTOR_AWARENESS_MASK) &&
        (ActorThinkingFlags & (ACTOR_SOLID_CONTACT | ACTOR_TERRAIN_BLOCKED)))
    {
        if (CurrentActorThinking->floor_heights[ACTOR_AHEAD] != TERRAIN_MISSING)
            return input;
        if (!CurrentActorThinking->forced_input)
        {
            if ((input & PAD_RIGHT) && CurrentActorThinking->floor_heights[ACTOR_RIGHT] != TERRAIN_MISSING)
                CurrentActorThinking->forced_input = (600 / CurrentActor->turn + 1) | (PAD_RIGHT << 16);
            else if ((input & PAD_LEFT) && CurrentActorThinking->floor_heights[ACTOR_LEFT] != TERRAIN_MISSING)
                CurrentActorThinking->forced_input = (600 / CurrentActor->turn + 1) | (PAD_LEFT << 16);
            else
                input = 0;
        }
    }
    return input;
}
