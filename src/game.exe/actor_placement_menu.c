#include "actor_ai.h"

int sprintf(char *destination, const char *format, ...);

int FormatActorRoute(int index, char lines[][64])
{
    char *actions[5] = {
        ActorRouteStayText, ActorRouteLeftText, ActorRouteRightText,
        ActorRouteEmptyText, ActorRouteBackText
    };
    ActorPlacement *placement;
    ActorRoute *route;
    int point;

    if (index == -1)
        return -1;
    placement = &ActorPlacements[index];
    route = &ActorRoutes[placement->route];
    sprintf(lines[0], ActorRouteHeaderFormat, index, route->count);
    for (point = 0; point < route->count;) {
        int row = point + 1;

        sprintf(lines[row], ActorRoutePointFormat, row,
            route->points[point].x / 1000, route->points[point].z / 1000,
            actions[route->points[point].action], route->points[point].wait);
        point = row;
    }
    return route->count;
}

void SetActorPlacementMenuText(int index, DebugMenuEntry *entries)
{
    ActorPlacement *placement = &ActorPlacements[index];
    ActorDefinition *definition;
    char *name;

    for (definition = ActorDefinitions; definition->kind != placement->kind; definition++)
        ;
    name = definition->model_name;
    entries[1].text = ActorPlacementSeparator;
    entries[0].text = name;
    entries[2].text = ActorIdleMenuLabels[placement->thinking & ACTOR_THINK_IDLE_MASK];
    entries[3].text = ActorNoticeMenuLabels[(placement->thinking & ACTOR_THINK_SUSPICIOUS_MASK) >> 4];
    entries[4].text = ActorCombatMenuLabels[(placement->thinking & ACTOR_THINK_COMBAT_MASK) >> 8];
    entries[5].text = ActorLostTargetMenuLabels[((short)placement->thinking & ACTOR_THINK_SEARCH_MASK) >> 12];
}
