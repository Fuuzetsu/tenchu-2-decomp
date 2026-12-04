#include "actor_ai.h"

void AppendActorRoutePoint(int index, VECTOR *position, int action, int wait)
{
    ActorPlacement *placement;
    ActorRoute *route;
    int route_index;

    if (index == -1)
        return;
    placement = &ActorPlacements[index];
    if (placement->route <= 0) {
        route_index = FindFreeActorRoute();
        if (route_index == -1) {
            DebugMenu(ActorRouteFullMessage, ActorRouteErrorMenu);
            return;
        }
        route = &ActorRoutes[route_index];
        placement->route = route_index;
        route->owner = index;
    } else
        route = &ActorRoutes[placement->route];
    if (route->count < ACTOR_ROUTE_POINT_COUNT) {
        route->points[route->count] = *(ActorRoutePoint *)position;
        route->points[route->count].action = action;
        route->points[route->count].wait = wait;
        route->count++;
    }
}
