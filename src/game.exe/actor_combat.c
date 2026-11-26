#include "actor_ai.h"

short ThinkActorCombat(void)
{
    short input;

    if ((CurrentActor->kind & 0xe0) == 0xe0 || !(GameTick & 3))
        CurrentActorThinking->input_ticks++;
    input = ActorCombatPrograms[CurrentActor->weapon->kind >> 12]();
    if (!(input & PAD_ATTACK))
    {
        if (CurrentActor->state != ACTOR_STATE_ATTACK)
            CurrentActorThinking->input_ticks += CurrentActorThinking->input_ticks != 255;
    }
    else
    {
        CurrentActorThinking->input_ticks = 0;
        if (CurrentActor->pad.buttons & PAD_ATTACK)
            input &= (0xffff & ~PAD_ATTACK);
    }
    ActorCombatPhase = (ActorCombatPhase + 0x6db) & 4095;
    return input;
}
