#include "mission.h"
#include "actor_ai.h"
#include "model_draw.h"

/* The original reserves 232 stack bytes; this draft needs 40. */
void LoadMissionActors(short character, short map)
{
    VECTOR start;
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
