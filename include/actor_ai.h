#ifndef TENCHU2_ACTOR_AI_H
#define TENCHU2_ACTOR_AI_H

#include "actor_control.h"

typedef struct ActorThinkingRegistration {
    short code;
    ActorThinkingFunction function;
} ActorThinkingRegistration;

extern ActorThinkingRegistration ActorThinkingRegistrations[];

short IgnoreActorInput(void);
short ReadCurrentActorPad1(void);
short ReadCurrentActorPad2(void);
short ThinkActorStationary(void);
short ThinkActorLookAround(void);
short ThinkActorSleep(void);

#endif
