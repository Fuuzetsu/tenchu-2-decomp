#include "actor_ai.h"

/* Retail reserves 48 stack bytes; this draft reserves 40. Other code matches. */

int abs(int value);
int rand(void);

short GetActorChaseInput(int reach)
{
    int x, z;
    short angle, side, input;

    if (!CurrentActor->target)
        return 0;
    x = CurrentActor->target->position->vx + CurrentActorThinking->chase_offset.vx -
        CurrentActorPosition->vx;
    z = CurrentActor->target->position->vz + CurrentActorThinking->chase_offset.vz -
        CurrentActorPosition->vz;
    if ((abs(x) < 500 && abs(z) < 500) || CurrentActorThinking->target_distance < reach)
        return 0;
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
