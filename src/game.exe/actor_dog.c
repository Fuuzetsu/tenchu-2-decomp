#include "actor_ai.h"

short ThinkActorDog(void)
{
    short input;

    if (CurrentActor->state == ACTOR_STATE_ATTACK || CurrentActor->state == ACTOR_STATE_JUMP)
    {
        CurrentActorThinking->phase = 0;
        return 0;
    }
    if (CurrentActorThinking->target_distance < 2000 && ActorFacingAngle < 200)
        return 0x8000;
    CurrentActorThinking->phase++;
    input = GetActorMovementInput(0, 0);
    if (CurrentActorThinking->phase < 30)
        input = PAD_UP;
    /* Retail retains this unreachable bark: zero was handled above. */
    else if (!CurrentActorThinking->phase)
        PlayActorVoice(CurrentActor, 7);
    else if (CurrentActorThinking->phase < 90)
        input &= PAD_HORIZONTAL;
    if (CurrentActor->pad.buttons & 0x8000)
        input &= 0x7fff;
    return input;
}
