#include "camera.h"
#include "actor_control.h"

int ClipCameraRay(VECTOR *near, VECTOR *far, VECTOR *result)
{
    VECTOR position, *hit;
    SVECTOR step;
    int limit, i, floor, height, length;

    limit = 21;
    if (CurrentSequence == SEQUENCE_RIKIMARU_YUKI_FIGHT ||
        CurrentSequence == SEQUENCE_RIKIMARU_FINAL_DAWN_WEAKEN ||
        CurrentSequence == SEQUENCE_RIKIMARU_KAGAMI_FIGHT ||
        CurrentSequence == SEQUENCE_TATSUMARU_SHADOW_PURSUIT_REACH)
        limit = 31;
    position = *CameraActor->position;
    floor = GetTerrainHeight(position.vx, position.vy - 10, position.vz,
        TERRAIN_HEIGHT_UNCACHED);
    if (floor != TERRAIN_MISSING) {
        for (i = 0; i < limit; i++) {
            height = GetTerrainHeight(position.vx, position.vy - 10, position.vz,
                TERRAIN_HEIGHT_UNCACHED);
            if (CameraMode == CAMERA_SWIM) {
                if (height < floor && (TerrainMaterial & (TERRAIN_BLOCKER | TERRAIN_WATER))) {
                    position.vy += 1000;
                    break;
                }
            } else if (height < floor && (TerrainMaterial & TERRAIN_BLOCKER)) {
                height = position.vy;
                position.vy += 1000;
                if ((CurrentSequence == SEQUENCE_RIKIMARU_FINAL_DAWN_WEAKEN ||
                     CurrentSequence == SEQUENCE_RIKIMARU_KAGAMI_FIGHT) &&
                    TerrainLastNode->y < -2500)
                    position.vy = height + 2500;
                if (CurrentSequence == SEQUENCE_RIKIMARU_YUKI_FIGHT && TerrainLastNode->y < -600)
                    position.vy += 1500;
                break;
            }
            position.vy -= 200;
        }
        if (i != limit && far->vy < position.vy)
            far->vy = position.vy;
    }
    /* Narrow the endpoint difference before dividing it into 32 steps. */
    setVector(&step, far->vx - near->vx, far->vy - near->vy,
              far->vz - near->vz);
    step.vx >>= 5;
    step.vy >>= 5;
    step.vz >>= 5;
    near->vx -= step.vx;
    if (CameraMode != CAMERA_STEALTH)
        near->vy -= step.vy;
    near->vz -= step.vz;
    hit = 0;
    position = *near;
    for (i = 0; i < 34; i++) {
        if (GetTerrainHeight(position.vx, position.vy, position.vz,
                TERRAIN_HEIGHT_UNCACHED) == TERRAIN_MISSING) {
            hit = &position;
            break;
        }
        position.vx += step.vx;
        position.vy += step.vy;
        position.vz += step.vz;
    }
    if (hit) {
        *result = *hit;
        length = GetVectorLength(step.vx, step.vy, step.vz);
        if (length == 0)
            length = 1;
        /* Retreat scales use integer quotients before multiplying each step. */
        result->vx -= step.vx * (400 / length);
        result->vy -= step.vy * (200 / length);
        result->vz -= step.vz * (400 / length);
        step.vx <<= 5;
        step.vy <<= 5;
        step.vz <<= 5;
        length = GetVectorLength(step.vx, step.vy, step.vz);
        if (length == 0)
            length = 1;
        limit = (GetVectorLength(near->vx - result->vx, near->vy - result->vy,
            near->vz - result->vz) << 12) / length;
    } else {
        *result = *far;
        limit = 4096;
    }
    return limit;
}
