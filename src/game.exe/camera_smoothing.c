#include "camera.h"
#include "actor_control.h"

void SmoothCameraVector(VECTOR *source, VECTOR *target, VECTOR *difference,
                        CameraSmoothing *info)
{
    int dx, dy, dz, length, limit, speed, alignment;
    SVECTOR delta;

    dx = target->vx - source->vx;
    dy = target->vy - source->vy;
    dz = target->vz - source->vz;
    length = GetVectorLength(dx, dy, dz);
    if (length == 0) {
        /* A stationary target leaves the previous speed and direction intact. */
        setVector(difference, 0, 0, 0);
        return;
    }
    limit = length >> info->shift;
    /* Length uses full differences; alignment and motion use narrowed axes. */
    setVector(&delta, dx, dy, dz);
    alignment = VectorCosineS(&delta, &info->previous);
    speed = info->speed * (alignment + 4096) / 8192;
    speed += info->acceleration;
    if (limit < speed)
        speed = limit;
    info->speed = speed;
    setVector(difference, delta.vx * speed / length,
              delta.vy * speed / length, delta.vz * speed / length);
    setVector(&info->previous, delta.vx, delta.vy, delta.vz);
}

/* The two view triples are twelve bytes apart; vector helpers touch XYZ only. */
#define VIEW_EYE(view) ((VECTOR *)(view))
#define VIEW_LOOK(view) ((VECTOR *)&(view)->vrx)

void MakeCameraDifference(GsRVIEW2 *source, GsRVIEW2 *target, GsRVIEW2 *difference)
{
    if (CameraSnap == CAMERA_SNAP) {
        difference->vpx = target->vpx - source->vpx;
        difference->vpy = target->vpy - source->vpy;
        difference->vpz = target->vpz - source->vpz;
        difference->vrx = target->vrx - source->vrx;
        difference->vry = target->vry - source->vry;
        difference->vrz = target->vrz - source->vrz;
    } else if (CameraMode == CAMERA_TURN) {
        SmoothCameraVector(VIEW_LOOK(source), VIEW_LOOK(target),
            VIEW_LOOK(difference), &CameraLookSmoothing);
        CameraEyeSmoothing.shift = 3;
        SmoothCameraVector(VIEW_EYE(source), VIEW_EYE(target),
            VIEW_EYE(difference), &CameraEyeSmoothing);
        CameraEyeSmoothing.shift = CAMERA_EYE_SMOOTH_SHIFT;
    } else if (CameraMode == CAMERA_CROUCH &&
        CameraActor->motion.action == ACTOR_ACTION_CROUCH_DODGE_BACKWARD) {
        SmoothCameraVector(VIEW_LOOK(source), VIEW_LOOK(target),
            VIEW_LOOK(difference), &CameraLookSmoothing);
        CameraEyeSmoothing.shift = 1;
        SmoothCameraVector(VIEW_EYE(source), VIEW_EYE(target),
            VIEW_EYE(difference), &CameraEyeSmoothing);
        CameraEyeSmoothing.shift = CAMERA_EYE_SMOOTH_SHIFT;
    } else if (CameraMode == CAMERA_BACKWARD &&
        CameraActor->motion.action == ACTOR_ACTION_READY_BACKWARD) {
        CameraLookSmoothing.shift = 1;
        CameraEyeSmoothing.shift = 2;
        CameraLookSmoothing.acceleration = CAMERA_BACKWARD_ACCELERATION;
        CameraEyeSmoothing.acceleration = CAMERA_BACKWARD_ACCELERATION;
        SmoothCameraVector(VIEW_LOOK(source), VIEW_LOOK(target),
            VIEW_LOOK(difference), &CameraLookSmoothing);
        SmoothCameraVector(VIEW_EYE(source), VIEW_EYE(target),
            VIEW_EYE(difference), &CameraEyeSmoothing);
        CameraLookSmoothing.acceleration = CAMERA_SMOOTH_ACCELERATION;
        CameraEyeSmoothing.acceleration = CAMERA_SMOOTH_ACCELERATION;
        CameraLookSmoothing.shift = CAMERA_LOOK_SMOOTH_SHIFT;
        CameraEyeSmoothing.shift = CAMERA_EYE_SMOOTH_SHIFT;
    } else {
        if (CameraMode == CAMERA_FALL) {
            SmoothCameraVector(VIEW_LOOK(source), VIEW_LOOK(target),
                VIEW_LOOK(difference), &CameraLookSmoothing);
            difference->vry = (target->vry - source->vry) >> 1;
            SmoothCameraVector(VIEW_EYE(source), VIEW_EYE(target),
                VIEW_EYE(difference), &CameraEyeSmoothing);
        } else {
            SmoothCameraVector(VIEW_LOOK(source), VIEW_LOOK(target),
                VIEW_LOOK(difference), &CameraLookSmoothing);
            SmoothCameraVector(VIEW_EYE(source), VIEW_EYE(target),
                VIEW_EYE(difference), &CameraEyeSmoothing);
        }
    }
}
