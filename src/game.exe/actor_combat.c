#include "actor_ai.h"

short ThinkActorCombat(void)
{
    short input;

    /* IDs with low-byte bits 0xe0 set advance every update; others advance
     * every fourth game tick. This byte increment can wrap. Only the later
     * nonattacking increment saturates. */
    if ((CurrentActor->kind & 0xe0) == 0xe0 || !(GameTick & 3))
        CurrentActorThinking->input_ticks++;
    input = ActorCombatPrograms[CurrentActor->weapon->kind >> WEAPON_CATEGORY_SHIFT]();
    if (!(input & PAD_ATTACK))
    {
        if (CurrentActor->state != ACTOR_STATE_ATTACK)
            CurrentActorThinking->input_ticks += CurrentActorThinking->input_ticks != ACTOR_COMBAT_COUNTER_MAX;
    }
    else
    {
        CurrentActorThinking->input_ticks = 0;
        if (CurrentActor->pad.buttons & PAD_ATTACK)
            input &= (0xffff & ~PAD_ATTACK);
    }
    /* Player dispatch resets this phase. In GAME, the unchecked difficulty-zero
     * item-odds index reaches its adjacent halfword. */
    ActorCombatPhase = (ActorCombatPhase + ACTOR_COMBAT_PHASE_STEP) & ACTOR_COMBAT_PHASE_MASK;
    return input;
}
