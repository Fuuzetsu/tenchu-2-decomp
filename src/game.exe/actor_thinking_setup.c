#include "actor_ai.h"

/* Input dispatch selects the current actor's context before invoking callbacks. */
ActorThinking *CurrentActorThinking = 0;

int rand(void);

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
            if (GameDifficulty == GAME_DIFFICULTY_EASY &&
                (mode & ACTOR_THINK_IDLE_MASK) == ACTOR_THINK_LOOK_AROUND && (rand() & 1))
                thinking->functions[ACTOR_AWARENESS_IDLE] = ThinkActorSleep;
            if (GameDifficulty == GAME_DIFFICULTY_HARD && (mode & ACTOR_THINK_IDLE_MASK) == ACTOR_THINK_SLEEP)
                thinking->functions[ACTOR_AWARENESS_IDLE] = ThinkActorLookAround;
            break;
        }
    }
    if (mode >= ACTOR_THINK_FIRST_AI)
        flags = ACTOR_AI_ENABLED;
    return flags;
}
