#include "actor_ai.h"

short SetupActorThinking(ActorThinking *thinking, short code)
{
    unsigned short mode = code;
    unsigned short flags = 0;
    short slot, index;

    if (mode < 3)
        thinking->functions[0] = ActorThinkingRegistrations[(short)mode].function;
    else
    {
        for (slot = 0; slot < ACTOR_AWARENESS_COUNT; slot++)
        {
            for (index = 0; ((short)mode & (0xf << (slot * 4))) !=
                            ActorThinkingRegistrations[index].code; index++)
                ;
            thinking->functions[slot] = ActorThinkingRegistrations[index].function;
        }
    }
    if (mode >= 3)
        flags = ACTOR_AI_ENABLED;
    return flags;
}
