#include "camera.h"
#include "actor_control.h"

int rand(void);

void SelectStealthCamera(GsRVIEW2 *difference, int preferred)
{
    VECTOR points[CAMERA_POINT_COUNT], clipped;
    SVECTOR *pose;
    int variant, index, tries;

    if (preferred) {
        variant = 0;
        if (CurrentCharacter < STEALTH_CAMERA_CHARACTER_COUNT)
            variant = CurrentCharacter;
        if (rand() & 1) {
            pose = StealthCameraPoses[CameraActor->motion.action & 7][variant];
            TransformCameraEndpoints(CameraActor->rotation, pose, points, 1);
            if (ClipCameraRay(&points[CAMERA_EYE_NEAR], &points[CAMERA_EYE_FAR], &clipped) >= 4096) {
                SolveCameraPlacement(CameraActor->rotation, pose, difference);
                return;
            }
        }
    }
    variant = STEALTH_CAMERA_FALLBACK;
    index = rand() % STEALTH_CAMERA_STYLE_COUNT;
    tries = 0;
    do {
        pose = StealthCameraPoses[index][variant];
        TransformCameraEndpoints(CameraActor->rotation, pose, points, 0);
        if (ClipCameraRay(&points[CAMERA_EYE_NEAR],
                          &points[CAMERA_EYE_FAR], &clipped) >= 4096) {
            SolveCameraPlacement(CameraActor->rotation, pose, difference);
            return;
        }
        index++;
        if (index > STEALTH_CAMERA_STYLE_COUNT - 1)
            index = 0;
        tries++;
    } while (tries < STEALTH_CAMERA_STYLE_COUNT);
    if (preferred)
        SolveCameraPlacement(CameraActor->rotation,
            StealthCameraPoses[CameraActor->motion.action & 7][variant], difference);
    else
        SolveCameraPlacement(CameraActor->rotation,
            StealthCameraPoses[STEALTH_CROUCHING][STEALTH_CAMERA_FALLBACK], difference);
}
