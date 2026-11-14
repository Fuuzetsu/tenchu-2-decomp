#ifndef TENCHU2_ACTOR_CONTROL_H
#define TENCHU2_ACTOR_CONTROL_H

#include "actor.h"

extern unsigned short CurrentInput;
extern short CurrentActionSpeed;
extern int GameTick, ScriptMode, CameraMode;
extern Actor *CameraActor;
extern void (*ActorStateHandlers[])(void);

void ControlCurrentActorDamage(void);
void ControlCurrentActorFalling(void);
short ControlCurrentActorWater(void);
void SelectActorItem(Actor *actor, short previous);
void PlayActorSound(Actor *actor, short sound);

#endif
