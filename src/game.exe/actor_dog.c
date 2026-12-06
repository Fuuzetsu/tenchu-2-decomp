#include "actor_ai.h"

enum {
    DOG_ATTACK_RANGE = 2000,
    DOG_ATTACK_ANGLE = 200,
    DOG_FORWARD_UPDATES = 30,
    DOG_FULL_STEERING_UPDATES = 90
};

short ThinkActorDog(void)
{
    short input;

    if (CurrentActor->state == ACTOR_STATE_ATTACK || CurrentActor->state == ACTOR_STATE_JUMP)
    {
        CurrentActorThinking->phase = 0;
        return 0;
    }
    if (CurrentActorThinking->target_distance < DOG_ATTACK_RANGE &&
        ActorFacingAngle < DOG_ATTACK_ANGLE)
        return PAD_ATTACK;
    /* This byte counts callback updates, not elapsed game ticks. */
    CurrentActorThinking->phase++;
    input = GetActorMovementInput(0, 0);
    if (CurrentActorThinking->phase < DOG_FORWARD_UPDATES)
        input = PAD_UP;
    /* Retail retains this unreachable bark: zero was handled above. */
    else if (!CurrentActorThinking->phase)
        PlayActorVoice(CurrentActor, ACTOR_VOICE_SUSPICIOUS);
    else if (CurrentActorThinking->phase < DOG_FULL_STEERING_UPDATES)
        input &= PAD_HORIZONTAL;
    if (CurrentActor->pad.buttons & PAD_ATTACK)
        input &= (0xffff & ~PAD_ATTACK);
    return input;
}
