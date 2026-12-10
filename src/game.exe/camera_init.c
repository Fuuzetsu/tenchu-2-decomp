#include "camera.h"
#include "actor_control.h"

void InitCamera(Actor *actor)
{
    SetModelColorEffect(0);
    if (!actor) {
        CameraReferenceView.rz = 0;
        CameraMode = CAMERA_NORMAL;
        CameraSnap = CAMERA_SNAP;
    } else {
        CameraActor = actor;
        CameraMode = CAMERA_NORMAL;
        CameraSnap = CAMERA_SNAP;
        /* The four-word stores overlap vrx and rz; keep their original order. */
        *CameraEyeVector(&CameraReferenceView) =
            *CameraLookVector(&CameraReferenceView) = *actor->position;
        CameraReferenceView.rz = 0;
        UpdateCamera();
    }
}
