#include "actor_ai.h"
#include "system.h"

int sprintf(char *destination, const char *format, ...);
void *memcpy(void *destination, const void *source, unsigned int size);

void ExportActorLayout(char *layout, int size)
{
    if (size < (int)sizeof(MissionActorLayout)) {
        sprintf(ActorLayoutErrorBuffer, ActorLayoutSizeErrorFormat,
                sizeof(MissionActorLayout), size);
        SystemOut(ActorLayoutErrorBuffer);
    } else {
        memcpy(layout, &Actors[0]->home, sizeof(VECTOR));
        memcpy(layout + ACTOR_LAYOUT_PLACEMENTS_OFFSET, ActorPlacements, ACTOR_PLACEMENT_COUNT * sizeof(ActorPlacement));
        memcpy(layout + ACTOR_LAYOUT_ROUTES_OFFSET, ActorRoutes, ACTOR_ROUTE_COUNT * sizeof(ActorRoute));
    }
}
