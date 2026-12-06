#include "actor_ai.h"
#include "memory.h"

ActorWaypoint *CreateActorPatrol(Actor *actor, ActorPlacement *placement)
{
    ActorRoute *route = &ActorRoutes[placement->route];
    ActorWaypoint *points;
    int i;

    if (route->count == 0) {
        actor->thinking.patrol.points = 0;
        return 0;
    }
    points = valloc((route->count + 1) * sizeof(ActorWaypoint));
    for (i = 0; i < route->count; i++) {
        points[i].x = route->points[i].x;
        points[i].z = route->points[i].z;
        points[i].action.packed = route->points[i].action;
        points[i].wait = route->points[i].wait;
    }
    points[i].x = actor->home.vx;
    points[i].z = actor->home.vz;
    points[i].action.packed = 0;
    points[i].wait = ACTOR_PATROL_END;
    actor->thinking.patrol.wait = 0;
    actor->thinking.patrol.index = 0;
    actor->thinking.patrol.points = points;
    return points;
}
