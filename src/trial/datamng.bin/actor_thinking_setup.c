#include "actor_ai.h"

/* Input dispatch selects the current actor's context before invoking callbacks. */
ActorThinking *CurrentActorThinking = 0;

short SetupActorThinking(ActorThinking *thinking, short code)
{
    unsigned short mode = code;
    unsigned short flags = 0;
    short slot, index;

    /* Direct input selects one registration. AI codes select four unshifted
     * nibble codes through the original unchecked registration searches. */
    if (mode < ACTOR_THINK_FIRST_AI)
        thinking->functions[ACTOR_AWARENESS_IDLE] = ActorThinkingRegistrations[(short)mode].function;
    else
    {
        for (slot = 0; slot < ACTOR_AWARENESS_COUNT; slot++)
        {
            for (index = 0; ((short)mode &
                            (ACTOR_THINK_FIELD_MASK << (slot * ACTOR_THINK_FIELD_BITS))) !=
                            ActorThinkingRegistrations[index].code; index++)
                ;
            thinking->functions[slot] = ActorThinkingRegistrations[index].function;
        }
    }
    if (mode >= ACTOR_THINK_FIRST_AI)
        flags = ACTOR_AI_ENABLED;
    return flags;
}
