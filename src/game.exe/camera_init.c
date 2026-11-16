#include "camera.h"
#include "actor_control.h"

void InitCamera(Actor *actor)
{
    SetModelColorEffect(0);
    if (!actor) {
        CameraReferenceView.rz = 0;
        CameraMode = CAMERA_NORMAL;
        CameraSnap = 1;
    } else {
        CameraActor = actor;
        CameraMode = CAMERA_NORMAL;
        CameraSnap = 1;
        *(VECTOR *)&CameraReferenceView.vpx =
            *(VECTOR *)&CameraReferenceView.vrx = *actor->position;
        CameraReferenceView.rz = 0;
        UpdateCamera();
    }
}
