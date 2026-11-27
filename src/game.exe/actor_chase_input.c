#include "actor_ai.h"

int abs(int value);
int rand(void);

short GetActorChaseInput(int reach)
{
    int x, z;
    short angle, side, input;
    short idle_input = 0;

    if (!CurrentActor->target)
        goto no_movement;
    x = CurrentActor->target->position->vx + CurrentActorThinking->chase_offset.vx -
        CurrentActorPosition->vx;
    z = CurrentActor->target->position->vz + CurrentActorThinking->chase_offset.vz -
        CurrentActorPosition->vz;
    if ((abs(x) < 500 && abs(z) < 500) || CurrentActorThinking->target_distance < reach)
    {
    no_movement:
        return idle_input;
    }
    /* Movement below uses the coordinates already sampled above. A newly
     * chosen chase offset affects a later call, not this call's input. */
    if (!(CurrentActorThinking->chase_offset.vx | CurrentActorThinking->chase_offset.vz))
    {
        angle = rand() & 2047;
        side = rcos(angle) * reach >> 12;
        GetMoveVector(&CurrentActorThinking->chase_offset, rsin(angle) * reach >> 12,
                      side, CurrentActorRotation->vy);
        CurrentActorThinking->chase_offset.vx >>= 12;
        CurrentActorThinking->chase_offset.vz >>= 12;
    }
    input = GetActorMovementInput(x, z);
    if (((ActorThinkingFlags & ACTOR_TERRAIN_BLOCKED) && (input & PAD_HORIZONTAL)) || ActorFacingAngle < 300)
        input |= PAD_UP;
    return input;
}
