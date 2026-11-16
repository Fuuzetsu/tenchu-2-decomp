#include "camera.h"
#include "actor_control.h"

int rand(void);

void SelectStealthCamera(GsRVIEW2 *difference, int preferred)
{
    VECTOR points[4], clipped;
    SVECTOR *pose;
    int variant, index, tries;

    if (preferred) {
        variant = 0;
        if (CurrentCharacter < 3)
            variant = CurrentCharacter;
        if (rand() & 1) {
            pose = StealthCameraPoses[CameraActor->motion.action & 7][variant];
            TransformCameraEndpoints(CameraActor->rotation, pose, points, 1);
            if (ClipCameraRay(&points[2], &points[3], &clipped) >= 4096) {
                SolveCameraPlacement(CameraActor->rotation, pose, difference);
                return;
            }
        }
    }
    variant = 3;
    index = rand() % 7;
    tries = 0;
    do {
        pose = StealthCameraPoses[index][variant];
        TransformCameraEndpoints(CameraActor->rotation, pose, points, 0);
        if (ClipCameraRay(&points[2], &points[3], &clipped) >= 4096) {
            SolveCameraPlacement(CameraActor->rotation, pose, difference);
            return;
        }
        index++;
        if (index > 6)
            index = 0;
        tries++;
    } while (tries < 7);
    if (preferred)
        SolveCameraPlacement(CameraActor->rotation,
            StealthCameraPoses[CameraActor->motion.action & 7][variant], difference);
    else
        SolveCameraPlacement(CameraActor->rotation, StealthCameraPoses[2][3], difference);
}
