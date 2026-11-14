#ifndef TENCHU2_ACTOR_CONTROL_H
#define TENCHU2_ACTOR_CONTROL_H

#include "actor.h"

enum ActorWaterDepth {
    WATER_SHALLOW = 0,
    WATER_WADING = 1,
    WATER_SWIMMING = 2,
    WATER_SUBMERGED = 3
};

extern unsigned short CurrentInput;
extern short CurrentActionSpeed;
extern int GameTick, ScriptMode, CameraMode;
extern Actor *CameraActor;
extern void (*ActorStateHandlers[])(void);
extern int CurrentWaterDepth, CurrentWaterSurface;

void ControlCurrentActorDamage(void);
void ControlCurrentActorFalling(void);
short ControlCurrentActorWater(void);
void ControlCurrentActorLedge(void);
void RecoverCurrentActor(void);
void SpawnCurrentActorSplash(short mode);
void SelectActorItem(Actor *actor, short previous);
void PlayActorSound(Actor *actor, short sound);

#endif
