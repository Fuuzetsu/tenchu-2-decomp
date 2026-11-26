#include "actor_ai.h"

int rand(void);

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
        switch (CurrentMap)
        {
        case 2:
        case 3:
        case 9:
        case 10:
        case 11:
        case 12:
        case 16:
        case 18:
        case 19:
            if (GameDifficulty == 3 && (mode & 0xf) == 3 && (rand() & 1))
                thinking->functions[ACTOR_AWARENESS_IDLE] = ThinkActorSleep;
            if (GameDifficulty == 1 && (mode & 0xf) == 6)
                thinking->functions[ACTOR_AWARENESS_IDLE] = ThinkActorLookAround;
            break;
        }
    }
    if (mode >= 3)
        flags = ACTOR_AI_ENABLED;
    return flags;
}
