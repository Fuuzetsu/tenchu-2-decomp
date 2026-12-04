#include "actor_ai.h"

int SetActorBait(Actor *actor, VECTOR *position)
{
    ActorThinking *thinking = &actor->thinking;

    actor->thinking.functions[ACTOR_AWARENESS_IDLE] = ThinkActorBait;
    actor->thinking.bait = position;
    actor->target = 0;
    actor->thinking.input_ticks = thinking->pause_ticks = thinking->behavior = thinking->phase = 0;
    actor->thinking.idle_wait = 0;
    return 0;
}

int RestoreActorIdleThinking(Actor *actor)
{
    ActorPlacement *placement = &ActorPlacements[actor->thinking.id];
    int index;

    for (index = 0; (placement->thinking & ACTOR_THINK_IDLE_MASK) != ActorThinkingRegistrations[index].code; index++)
        ;
    actor->thinking.functions[ACTOR_AWARENESS_IDLE] = ActorThinkingRegistrations[index].function;
    actor->thinking.bait = 0;
    actor->target = PlayerActor;
    return 0;
}
