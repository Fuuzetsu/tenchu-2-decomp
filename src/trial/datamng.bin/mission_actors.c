#include "mission.h"
#include "actor_ai.h"
#include "model_draw.h"

void LoadMissionActors(short character, short map)
{
    /* The common GAME/trial gap at SP+0x10..0x4f has no accesses.
     * Its original declarations and purpose are unknown. */
    unsigned char unused_stack[64];
    VECTOR start;
    /* GAME's pathname occupies this same SP+0x60..0xdf interval;
     * trial retains the interval without using it. */
    char path[128];
    int distance;

    start.vx = 0;
    start.vy = 0;
    start.vz = 0;
    start.pad = 0;
    GameDifficulty = 2;
    PlayerActor = CreateActor(character, &start);
    SetupActorThinking(&PlayerActor->thinking, ACTOR_THINK_PAD1);
    PlayerActor->thinking.id = 0;
    distance = ModelDepthLimit * 16;
    ActorNoticePosition.pad = 0;
    ActorSightRanges[0].notice = distance - 4000;
    ActorSightRanges[0].recognize = distance >> 1;
    ActorSightRanges[0].forget = distance + 2000;
    ActorSightRanges[1].notice = ActorSightRanges[0].notice * 7 / 10;
    ActorSightRanges[1].recognize = ActorSightRanges[0].recognize * 7 / 10;
    ActorSightRanges[1].forget = ActorSightRanges[0].forget * 7 / 10;
    ActorRadarValue = 0;
    ActorAlertTimer = 0;
    ActorFacingAngle = 0;
    ActorThinkingFlags = 0;
    ActorNearestDistance = 0;
    ActorVisibility = ACTOR_SIGHT_UNCHANGED;
    ActorPlayerInput = 0;
}
