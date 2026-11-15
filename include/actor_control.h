#ifndef TENCHU2_ACTOR_CONTROL_H
#define TENCHU2_ACTOR_CONTROL_H

#include "actor.h"
#include "camera.h"

enum ActorWaterDepth {
    WATER_SHALLOW = 0,
    WATER_WADING = 1,
    WATER_SWIMMING = 2,
    WATER_SUBMERGED = 3
};

enum ActorStatusResult {
    ACTOR_STATUS_NONE,
    ACTOR_STATUS_BURNING,
    ACTOR_STATUS_POISONED,
    ACTOR_STATUS_CONFUSED
};

typedef struct StealthEvent {
    short frame;
    unsigned char effect, parameter;
} StealthEvent;

typedef struct WeaponMotionFrame {
    short motion, frame;
} WeaponMotionFrame;

extern WeaponMotionFrame WeaponMotionFrames[];

enum StealthStyle {
    STEALTH_DRAWING, STEALTH_FALLING, STEALTH_CROUCHING, STEALTH_FRONT,
    STEALTH_BACK, STEALTH_RIGHT, STEALTH_LEFT
};

extern StealthEvent *StealthEventTables[3][7], *CurrentStealthEvent;
extern short StealthActions[7][2];
extern VECTOR StealthAttackOrigin;

extern short CurrentInput;
extern short CurrentActionSpeed;
extern int GameTick, ScriptMode;
extern short StoryState, GameDifficulty;
extern short LedgeCheckResult;
extern Actor *CameraActor;
extern void (*ActorStateHandlers[])(void);
extern int CurrentWaterDepth, CurrentWaterSurface;
extern int HiddenMissionCode;
extern TerrainProbe ActorWallProbe;

short UpdateCurrentActorStatus(void);
void ControlCurrentActorNormal(void);
void ControlCurrentActorReady(void);
void ControlCurrentActorCrouch(void);
void ControlCurrentActorSwimming(void);
void ControlCurrentActorWall(void);
TerrainProbe *TryEnterCurrentActorWall(void);
void StartCurrentActorCarry(void);
void SpawnActorStepDust(VECTOR *position, SVECTOR *velocity, int mode);
void StartCurrentActorJump(void);
void ControlCurrentActorJump(void);
void ControlCurrentActorTransitions(void);
void AlignCurrentActorToFloor(void);
void StartCurrentActorAttack(void);
void ControlCurrentActorAttack(void);
void ControlCurrentActorHurt(void);
void ControlCurrentActorDeath(void);
void StartCurrentActorItem(void);
void ControlCurrentActorDamage(void);
void ControlCurrentActorFalling(void);
short ControlCurrentActorWater(void);
short ControlCurrentActorLedge(void);
void UpdateCurrentActorLedge(void);
void RecoverCurrentActor(void);
void SpawnCurrentActorSplash(short mode);
void SpawnLandingDust(VECTOR *position, int mode);
void SelectActorItem(Actor *actor, short previous);
void PlayActorSound(VECTOR *position, short sound);
void RumbleActor(Actor *actor, short strength, short duration);

#endif
