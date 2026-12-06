#include "actor_ai.h"
#include "system.h"

int sprintf(char *destination, const char *format, ...);
void *memcpy(void *destination, const void *source, unsigned int size);

void ExportActorLayout(char *layout_bytes, int size)
{
    if (size < (int)sizeof(MissionActorLayout)) {
        sprintf(ActorLayoutErrorBuffer, ActorLayoutSizeErrorFormat,
                sizeof(MissionActorLayout), size);
        SystemOut(ActorLayoutErrorBuffer);
    } else {
        /* Keep the byte destination, including the start vector's unaligned
         * copy and both alignment paths for the placement/route arrays. */
        memcpy(layout_bytes, &Actors[0]->home, sizeof(VECTOR));
        memcpy(layout_bytes + ACTOR_LAYOUT_PLACEMENTS_OFFSET, ActorPlacements,
               ACTOR_PLACEMENT_COUNT * sizeof(ActorPlacement));
        memcpy(layout_bytes + ACTOR_LAYOUT_ROUTES_OFFSET, ActorRoutes,
               ACTOR_ROUTE_COUNT * sizeof(ActorRoute));
    }
}
