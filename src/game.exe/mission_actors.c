#include "mission.h"
#include "actor_ai.h"
#include "file.h"
#include "memory.h"
#include "model_draw.h"
#include "save_state.h"

int sprintf(char *destination, const char *format, ...);
void *memcpy(void *destination, const void *source, unsigned int size);

void LoadMissionActors(short character, short map)
{
    /* GAME and trial reserve SP+0x10..0x4f without accessing it.
     * The original declarations and purpose are unknown. */
    unsigned char unused_stack[64];
    VECTOR start;
    char path[128];
    /* A typed MissionActorLayout pointer removes the original memcpy
     * alignment branches; only the start vector takes a typed view. */
    char *layout_bytes;
    ActorPlacement *placement;
    short i;
    int j, kind, value, distance;

    GameDifficulty = GAME_DIFFICULTY_EASY - SaveState->difficulty_option;
    sprintf(path, ActorLayoutFormat, ActorLayoutDirectory, CurrentSequence);
    layout_bytes = LoadFile(path);
    start = *(VECTOR *)layout_bytes;
    ClearActorPlacements();
    memcpy(ActorPlacements, layout_bytes + ACTOR_LAYOUT_PLACEMENTS_OFFSET,
           ACTOR_PLACEMENT_COUNT * sizeof(ActorPlacement));
    memcpy(ActorRoutes, layout_bytes + ACTOR_LAYOUT_ROUTES_OFFSET,
           ACTOR_ROUTE_COUNT * sizeof(ActorRoute));
    for (i = 0; i < ACTOR_PLACEMENT_COUNT; i++)
        if (ActorPlacements[i].route != 0)
            ActorRoutes[ActorPlacements[i].route].owner = i;
    vfree(layout_bytes);
    PlayerActor = CreateActor(character, &start);
    SetupActorThinking(&PlayerActor->thinking, ACTOR_THINK_PAD1);
    PlayerActor->thinking.id = 0;
    for (i = 0; i < ACTOR_PLACEMENT_COUNT; i++) {
        placement = &ActorPlacements[i];
        kind = placement->kind;
        if (kind != -1) {
            int search_kind = kind;
            placement->kind = -1;
            for (j = 0; (value = MapActorKinds[map][character][j]) != -1; j++) {
                if (value == search_kind) {
                    placement->kind = value;
                    break;
                }
            }
            if (placement->kind != -1)
                CreatePlacedActor(i, 1);
        }
    }
    distance = ModelDepthLimit * 16;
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
    ActorNoticePosition.pad = 0;
}
