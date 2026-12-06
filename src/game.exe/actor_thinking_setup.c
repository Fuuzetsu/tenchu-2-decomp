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
        case GAME_MAP_THIEVES_VILLAGE:
        case GAME_MAP_BANDIT_VILLAGE:
        case GAME_MAP_DEMON_MOUNTAIN:
        case GAME_MAP_KUBON_ISLAND:
        case GAME_MAP_ISLAND_FORT:
        case GAME_MAP_LABOR_SHORTAGE:
        case GAME_MAP_CHERRY_TREE_HILL:
        case GAME_MAP_BAMBOO_FOREST:
        case GAME_MAP_KANSEN_CAVERNS:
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
