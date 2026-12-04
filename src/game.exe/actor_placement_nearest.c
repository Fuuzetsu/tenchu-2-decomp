#include "actor_ai.h"
#include "camera.h"

ActorPlacement *FindNearestActorPlacement(int distance, int *index)
{
    ActorPlacement *placement = ActorPlacements;
    int nearest = -1;
    int i, current;
    int x = CameraActor->position->vx;
    int y = CameraActor->position->vy;
    int z = CameraActor->position->vz;

    for (i = 0; i < ACTOR_PLACEMENT_COUNT; i++, placement++) {
        if (placement->kind != -1) {
            current = SquareRoot0((placement->x - x) * (placement->x - x) +
                                  (placement->y - y) * (placement->y - y) +
                                  (placement->z - z) * (placement->z - z));
            if (current < distance) {
                nearest = i;
                distance = current;
            }
        }
    }
    *index = nearest;
    return nearest != -1 ? &ActorPlacements[nearest] : 0;
}
