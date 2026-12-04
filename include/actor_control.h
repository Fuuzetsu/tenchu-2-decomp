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

enum StealthEffect {
    STEALTH_EFFECT_VICTIM_VOICE = 0,
    STEALTH_EFFECT_BLOOD = 1,
    STEALTH_EFFECT_ATTACKER_CUE = 2,
    STEALTH_EFFECT_CONTROL = 4
};

enum StealthControl {
    STEALTH_HOLD_WEAPON = 1,
    STEALTH_RELEASE_WEAPON,
    STEALTH_FREEZE_ROOT,
    STEALTH_FINISH,
    STEALTH_FOCUS_VICTIM
};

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

enum ActorLedgeResult {
    LEDGE_GRIP_NONE = 0,
    LEDGE_GRIP_VALID = 1,
    LEDGE_GRIP_TERRAIN_EFFECT = 2
};

/* These states also control sight, detection scoring and player input. Keep
 * the existing ordered comparisons: resurrection suppresses more than invisibility. */
enum ActorConcealmentMode {
    CONCEALMENT_NONE = 0,
    CONCEALMENT_CASTING = 1,
    CONCEALMENT_INVISIBLE = 2,
    CONCEALMENT_RESURRECTING = 3
};

extern int GameTick, ConcealmentMode;
extern short StoryState, GameDifficulty;
extern short LedgeCheckResult;
extern Actor *CameraActor;
extern void (*ActorStateHandlers[])(void);
extern int CurrentWaterDepth, CurrentWaterSurface;
extern TerrainProbe ActorWallProbe;

short UpdateCurrentActorStatus(void);
void ControlCurrentActorNormal(void);
void ControlCurrentActorReady(void);
void ControlCurrentActorCrouch(void);
void ControlCurrentActorSwimming(void);
void ControlCurrentActorWall(void);
TerrainProbe *TryEnterCurrentActorWall(void);
void StartCurrentActorCarry(void);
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
void SelectActorItem(Actor *actor, int previous);
void PlayActorSound(VECTOR *position, short sound);
void PlayActorVoiceRelativeTo(Actor *actor, VECTOR *reference, short voice);
void PlayActorSoundRelativeTo(VECTOR *position, VECTOR *reference, short sound);
void RumbleActor(Actor *actor, short strength, short duration);

#endif
