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

/* Signs refer to world X/Z, independent of the actor's yaw. */
enum CameraWallSide {
    CAMERA_WALL_NEG_Z = 1,
    CAMERA_WALL_NEG_X = 2,
    CAMERA_WALL_POS_Z = 4,
    CAMERA_WALL_POS_X = 8,
    CAMERA_WALL_MASK_COUNT = 16
};

enum {
    CAMERA_WALL_PROBE_STEP = 200,
    CAMERA_WALL_PROBE_COUNT = 12
};

void PushCameraFromWalls(VECTOR *position, int margin)
{
    short push[CAMERA_WALL_MASK_COUNT][2] = {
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
    direction.vz = -CAMERA_WALL_PROBE_STEP;
    TerrainCurrentNode = 0;
    hit = TraverseTerrainRay(&origin, &direction, CAMERA_WALL_PROBE_COUNT);
    if (hit && position->vz <= hit->vz + margin + CAMERA_WALL_PROBE_STEP)
        mask |= CAMERA_WALL_NEG_Z;

    direction.vx = -CAMERA_WALL_PROBE_STEP;
    direction.vz = 0;
    TerrainCurrentNode = 0;
    hit = TraverseTerrainRay(&origin, &direction, CAMERA_WALL_PROBE_COUNT);
    if (hit && position->vx <= hit->vx + margin + CAMERA_WALL_PROBE_STEP)
        mask |= CAMERA_WALL_NEG_X;

    direction.vx = 0;
    direction.vz = CAMERA_WALL_PROBE_STEP;
    TerrainCurrentNode = 0;
    hit = TraverseTerrainRay(&origin, &direction, CAMERA_WALL_PROBE_COUNT);
    if (hit && hit->vz - margin - CAMERA_WALL_PROBE_STEP <= position->vz)
        mask |= CAMERA_WALL_POS_Z;

    direction.vx = CAMERA_WALL_PROBE_STEP;
    direction.vz = 0;
    TerrainCurrentNode = 0;
    hit = TraverseTerrainRay(&origin, &direction, CAMERA_WALL_PROBE_COUNT);
    if (hit && hit->vx - margin - CAMERA_WALL_PROBE_STEP <= position->vx)
        mask |= CAMERA_WALL_POS_X;

    /* Masks 0/5/10/15 have no cardinal push: neither side or both opposite
     * sides on each axis. Only those masks receive the diagonal probes. */
    if ((short)(mask % 5) == 0) {
        /* Corner clearance is independent of the cardinal probe margin. */
        x = 600;
        if (margin > 500)
            x = 1000;
        direction.vx = direction.vz = -CAMERA_WALL_PROBE_STEP;
        TerrainCurrentNode = 0;
        hit = TraverseTerrainRay(&origin, &direction, CAMERA_WALL_PROBE_COUNT);
        if (hit && (position->vz <= hit->vz + x ||
                    position->vx <= hit->vx + x))
            mask |= CAMERA_WALL_NEG_Z | CAMERA_WALL_NEG_X;

        direction.vx = -CAMERA_WALL_PROBE_STEP;
        direction.vz = CAMERA_WALL_PROBE_STEP;
        TerrainCurrentNode = 0;
        hit = TraverseTerrainRay(&origin, &direction, CAMERA_WALL_PROBE_COUNT);
        if (hit && (position->vx <= hit->vx + x ||
                    hit->vz - x <= position->vz))
            mask |= CAMERA_WALL_NEG_X | CAMERA_WALL_POS_Z;

        direction.vx = CAMERA_WALL_PROBE_STEP;
        direction.vz = -CAMERA_WALL_PROBE_STEP;
        TerrainCurrentNode = 0;
        hit = TraverseTerrainRay(&origin, &direction, CAMERA_WALL_PROBE_COUNT);
        if (hit && (position->vz <= hit->vz + x ||
                    hit->vx - x <= position->vx))
            mask |= CAMERA_WALL_NEG_Z | CAMERA_WALL_POS_X;

        direction.vx = direction.vz = CAMERA_WALL_PROBE_STEP;
        TerrainCurrentNode = 0;
        hit = TraverseTerrainRay(&origin, &direction, CAMERA_WALL_PROBE_COUNT);
        if (hit && (hit->vz - x <= position->vz ||
                    hit->vx - x <= position->vx))
            mask |= CAMERA_WALL_POS_Z | CAMERA_WALL_POS_X;
    }
    x = push[mask][0];
    z = push[mask][1];
    position->vx += margin * x;
    position->vz += margin * z;
}
