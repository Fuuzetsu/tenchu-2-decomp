#include "actor.h"
#include "camera.h"
#include "terrain.h"

int GetActorTerrainPitch(Actor *actor)
{
    int x, z, first, second, angle;

    x = -rsin(actor->rotation->vy) / 16;
    z = -rcos(actor->rotation->vy) / 16;
    TerrainCurrentNode = 0;
    first = GetTerrainHeight(actor->position->vx, actor->position->vy,
        actor->position->vz, TERRAIN_HEIGHT_RELATIVE);
    if (first == TERRAIN_MISSING)
        return 0;
    TerrainCurrentNode = 0;
    second = GetTerrainHeight(actor->position->vx + x, actor->position->vy,
        actor->position->vz + z, TERRAIN_HEIGHT_RELATIVE);
    if (second == TERRAIN_MISSING || second - first < -699)
        return 0;
    angle = ratan2(second - first, 256);
    if (angle > 341)
        angle = 341;
    else if (angle < -341)
        angle = -341;
    return angle;
}

void PushCameraFromWalls(VECTOR *position, int margin)
{
    short push[16][2] = {
        {0, 0}, {0, 1}, {1, 0}, {1, 1},
        {0, -1}, {0, 0}, {1, -1}, {1, 0},
        {-1, 0}, {-1, 1}, {0, 0}, {0, 1},
        {-1, -1}, {-1, 0}, {0, -1}, {0, 0}
    };
    SVECTOR direction;
    VECTOR origin, *hit;
    short mask, x, z;

    mask = 0;
    direction.vx = direction.vy = direction.vz = 0;
    origin = *position;
    direction.vz = -200;
    TerrainCurrentNode = 0;
    hit = TraverseTerrainRay(&origin, &direction, 12);
    if (hit && position->vz <= hit->vz + margin + 200)
        mask |= 1;

    direction.vx = -200;
    direction.vz = 0;
    TerrainCurrentNode = 0;
    hit = TraverseTerrainRay(&origin, &direction, 12);
    if (hit && position->vx <= hit->vx + margin + 200)
        mask |= 2;

    direction.vx = 0;
    direction.vz = 200;
    TerrainCurrentNode = 0;
    hit = TraverseTerrainRay(&origin, &direction, 12);
    if (hit && hit->vz - margin - 200 <= position->vz)
        mask |= 4;

    direction.vx = 200;
    direction.vz = 0;
    TerrainCurrentNode = 0;
    hit = TraverseTerrainRay(&origin, &direction, 12);
    if (hit && hit->vx - margin - 200 <= position->vx)
        mask |= 8;

    if ((short)(mask % 5) == 0) {
        /* Corner clearance is independent of the cardinal probe margin. */
        x = 600;
        if (margin > 500)
            x = 1000;
        direction.vx = direction.vz = -200;
        TerrainCurrentNode = 0;
        hit = TraverseTerrainRay(&origin, &direction, 12);
        if (hit && (position->vz <= hit->vz + x ||
                    position->vx <= hit->vx + x))
            mask |= 3;

        direction.vx = -200;
        direction.vz = 200;
        TerrainCurrentNode = 0;
        hit = TraverseTerrainRay(&origin, &direction, 12);
        if (hit && (position->vx <= hit->vx + x ||
                    hit->vz - x <= position->vz))
            mask |= 6;

        direction.vx = 200;
        direction.vz = -200;
        TerrainCurrentNode = 0;
        hit = TraverseTerrainRay(&origin, &direction, 12);
        if (hit && (position->vz <= hit->vz + x ||
                    hit->vx - x <= position->vx))
            mask |= 9;

        direction.vx = direction.vz = 200;
        TerrainCurrentNode = 0;
        hit = TraverseTerrainRay(&origin, &direction, 12);
        if (hit && (hit->vz - x <= position->vz ||
                    hit->vx - x <= position->vx))
            mask |= 12;
    }
    x = push[mask][0];
    z = push[mask][1];
    position->vx += margin * x;
    position->vz += margin * z;
}
