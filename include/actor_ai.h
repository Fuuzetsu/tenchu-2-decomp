#ifndef TENCHU2_ACTOR_AI_H
#define TENCHU2_ACTOR_AI_H

#include "actor_control.h"

typedef struct ActorThinkingRegistration {
    short code;
    ActorThinkingFunction function;
} ActorThinkingRegistration;

extern ActorThinkingRegistration ActorThinkingRegistrations[];
extern ActorThinking *CurrentActorThinking;
extern short ActorAlertTimer, ActorVisibility;
extern int ActorFacingAngle;
extern unsigned int ActorThinkingFlags;
extern VECTOR ActorNoticePosition;
extern short ActorAlertDurations[3];

short IgnoreActorInput(void);
short ReadCurrentActorPad1(void);
short ReadCurrentActorPad2(void);
short ThinkActorStationary(void);
short ThinkActorLookAround(void);
short ThinkActorWander(void);
short ThinkActorPatrol(void);
short ThinkActorSleep(void);
short ThinkActorWatch(void);
short GetActorMovementInput(int x, int z);
short GetActorItemInput(unsigned char item);
short GetActorPatrolInput(Actor *actor);
void AlertActorDamage(void);
void SetActorAlert(short cause);
int GetActorRadarValue(int range, int distance);
short ThinkActorVictory(void);

#endif
