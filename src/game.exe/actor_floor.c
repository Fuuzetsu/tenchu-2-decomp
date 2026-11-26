#include "actor_control.h"

void AlignCurrentActorToFloor(void)
{
    SVECTOR offset;
    VECTOR *position;
    int front, back;
    unsigned short material;

    material = CurrentActor->terrain.material & TERRAIN_CLASS_MASK;
    if (material == TERRAIN_WATER || material == TERRAIN_SUBMERGED ||
        !(CurrentActor->flags & ACTOR_TERRAIN_STEPS))
        return;
    GetMoveSpeed(&offset, 1000, 0, CurrentActorRotation->vy);
    position = GetModelWorldPoint(&CurrentActor->model->parts[0].coord, 0);
    front = GetTerrainHeight(position->vx + offset.vx, position->vy - 1000,
        position->vz + offset.vz, TERRAIN_HEIGHT_SURFACE);
    back = GetTerrainHeight(position->vx - offset.vx, position->vy - 1000,
        position->vz - offset.vz, TERRAIN_HEIGHT_SURFACE);
    if (front != TERRAIN_MISSING && back != TERRAIN_MISSING)
    {
        front -= position->vy;
        back -= position->vy;
        if (front > 0 && front <= 1000 && back <= 1500 - front)
            CurrentActorRotation->vx = ratan2(front, 1000);
        else if (back > 0 && back <= 1000 && front <= 1500 - back)
            CurrentActorRotation->vx = -ratan2(back, 1000);
        UpdateModelPart(&CurrentActor->model->root);
    }
}
