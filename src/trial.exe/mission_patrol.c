#include "trial_mission.h"
#include "memory.h"

void *memset(void *destination, int value, unsigned int size);

TrialActorWaypoint *CreateTrialActorPatrol(Actor *actor, short placement_index)
{
    TrialMapPlacement *placement = &TrialMapPlacements[placement_index];
    TrialActorWaypoint *point = (TrialActorWaypoint *)0x1f800000;
    TrialActorWaypoint *points;
    short column, row;
    int i;
    unsigned char command;
    short direction;

    if (placement->route_count < 2) {
        actor->thinking.patrol.points = 0;
        return 0;
    }
    points = valloc((placement->route_count + 1) * sizeof(*points));
    column = placement->column;
    row = placement->row;
    for (i = 0; i < placement->route_count; i++) {
        memset(point, 0, sizeof(*point));
        command = placement->route[i];
        if (!(command >> 7)) {
            direction = command & 3;
            if (direction == 0)
                row--;
            else if (direction == 1)
                column++;
            else if (direction == 2)
                row++;
            else
                column--;
            point->direction = direction;
            point->wait = 0;
        } else {
            point->direction = (command & 12) >> 2;
            point->wait = (placement->route[i] & 0x70) >> 4;
        }
        point->x = column * 2000 - 31000;
        point->z = 31000 - row * 2000;
        points[i] = *point;
    }
    /* Only the sentinel's wait field is written. */
    points[placement->route_count].wait = -1;
    actor->thinking.patrol.wait = 1;
    actor->thinking.patrol.index = 0;
    actor->thinking.patrol.points = (ActorWaypoint *)points;
    return points;
}
