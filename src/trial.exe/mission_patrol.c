#include "trial_mission.h"
#include "trial_patrol.h"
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
        if (!(command >> TRIAL_PATROL_STATIONARY_SHIFT)) {
            direction = command & TRIAL_PATROL_DIRECTION_MASK;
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
            point->direction = (command & TRIAL_PATROL_FACING_MASK) >> TRIAL_PATROL_FACING_SHIFT;
            point->wait = (placement->route[i] & TRIAL_PATROL_WAIT_MASK) >> TRIAL_PATROL_WAIT_SHIFT;
        }
        point->x = column * TRIAL_MAP_CELL_SIZE - TRIAL_MAP_CENTER_OFFSET_X;
        point->z = TRIAL_MAP_CENTER_OFFSET_Z - row * TRIAL_MAP_CELL_SIZE;
        points[i] = *point;
    }
    /* Only the sentinel's wait field is written. */
    points[placement->route_count].wait = ACTOR_PATROL_END;
    actor->thinking.patrol.wait = 1;
    actor->thinking.patrol.index = 0;
    actor->thinking.patrol.points = (ActorWaypoint *)points;
    return points;
}
