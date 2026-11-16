#include "actor_ai.h"

void ClearActorPlacementRoute(int index)
{
    ActorPlacement *placement;
    ActorRoute *route;
    int route_index;

    if (index != -1) {
        placement = &ActorPlacements[index];
        route_index = placement->route;
        if (route_index > 0) {
            placement->route = 0;
            route = &ActorRoutes[route_index];
            route->owner = -1;
            route->count = 0;
        }
    }
}
