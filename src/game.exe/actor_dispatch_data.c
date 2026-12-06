#include "actor_control.h"
#include "item.h"

void (*ActorStateHandlers[12])(void) = {
    ControlCurrentActorNormal,
    ControlCurrentActorReady,
    ControlCurrentActorCrouch,
    ControlCurrentActorWall,
    UpdateCurrentActorLedge,
    ControlCurrentActorSwimming,
    ControlCurrentActorJump,
    ControlCurrentActorTransitions,
    ControlCurrentActorItem,
    ControlCurrentActorAttack,
    ControlCurrentActorHurt,
    ControlCurrentActorDeath
};

unsigned char TerrainLedgeTransitions[16] = {
    0, 0, 0, 0,
    0, 0, 0, 1,
    0, 1, 0, 0,
    0, 1, 1, 0
};

short StealthActions[STEALTH_STYLE_COUNT][2] = {
    {ACTOR_ACTION_STEALTH_DRAWING, ACTOR_ACTION_DEATH_STEALTH_DRAWING},
    {ACTOR_ACTION_STEALTH_FALLING, ACTOR_ACTION_DEATH_STEALTH_FALLING},
    {ACTOR_ACTION_STEALTH_CROUCHING, ACTOR_ACTION_DEATH_STEALTH_CROUCHING},
    {ACTOR_ACTION_STEALTH_FRONT, ACTOR_ACTION_DEATH_STEALTH_FRONT},
    {ACTOR_ACTION_STEALTH_BACK, ACTOR_ACTION_DEATH_STEALTH_BACK},
    {ACTOR_ACTION_STEALTH_RIGHT, ACTOR_ACTION_DEATH_STEALTH_RIGHT},
    {ACTOR_ACTION_STEALTH_LEFT, ACTOR_ACTION_DEATH_STEALTH_LEFT}
};

short SwimProbeCorners[4][2] = {
    {-1, -1}, {1, -1}, {-1, 1}, {1, 1}
};

short CorpseProbeCorners[4][2] = {
    {-1, -1}, {1, -1}, {-1, 1}, {1, 1}
};

short TerrainWallAngles[16] = {
    -1, 2560, 1536, 2048,
    3584, 3072, -1, -1,
    512, -1, 1024, -1,
    0, -1, -1, -1
};

short TerrainEscapeDirections[16][2] = {
    {0, 0}, {1, 1}, {-1, 1}, {0, 1},
    {1, -1}, {1, 0}, {-1, -1}, {1, 1},
    {-1, -1}, {1, -1}, {-1, 0}, {-1, 1},
    {0, -1}, {1, -1}, {-1, -1}, {0, 0}
};

short TerrainCorners[4][2] = {
    {-1, -1}, {1, -1}, {-1, 1}, {1, 1}
};

unsigned char TerrainBlockedTransitions[16] = {
    0, 0, 0, 0,
    0, 0, 0, 1,
    0, 1, 0, 0,
    0, 1, 1, 0
};
