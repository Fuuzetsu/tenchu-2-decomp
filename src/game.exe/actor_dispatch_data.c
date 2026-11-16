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

short StealthActions[7][2] = {
    {0x926, 0xb16},
    {0x924, 0xb14},
    {0x925, 0xb15},
    {0x920, 0xb10},
    {0x921, 0xb11},
    {0x922, 0xb12},
    {0x923, 0xb13}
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
