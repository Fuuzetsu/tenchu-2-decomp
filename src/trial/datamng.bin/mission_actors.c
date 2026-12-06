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
    GameDifficulty = GAME_DIFFICULTY_NORMAL;
    PlayerActor = CreateActor(character, &start);
    SetupActorThinking(&PlayerActor->thinking, ACTOR_THINK_PAD1);
    PlayerActor->thinking.id = 0;
    distance = ModelDepthLimit * 16;
    ActorNoticePosition.pad = 0;
    ActorSightRanges[ACTOR_SIGHT_STANDING].notice = distance - 4000;
    ActorSightRanges[ACTOR_SIGHT_STANDING].recognize = distance >> 1;
    ActorSightRanges[ACTOR_SIGHT_STANDING].forget = distance + 2000;
    ActorSightRanges[ACTOR_SIGHT_CROUCHING].notice = ActorSightRanges[ACTOR_SIGHT_STANDING].notice * 7 / 10;
    ActorSightRanges[ACTOR_SIGHT_CROUCHING].recognize = ActorSightRanges[ACTOR_SIGHT_STANDING].recognize * 7 / 10;
    ActorSightRanges[ACTOR_SIGHT_CROUCHING].forget = ActorSightRanges[ACTOR_SIGHT_STANDING].forget * 7 / 10;
    ActorRadarValue = 0;
    ActorAlertTimer = 0;
    ActorFacingAngle = 0;
    ActorThinkingFlags = 0;
    ActorNearestDistance = 0;
    ActorVisibility = ACTOR_SIGHT_UNCHANGED;
    ActorPlayerInput = 0;
}
