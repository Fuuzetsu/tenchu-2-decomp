#include "camera.h"

CameraSmoothing CameraLookSmoothing = {
    CAMERA_LOOK_SMOOTH_SHIFT, CAMERA_SMOOTH_ACCELERATION, 0, {0, 0, 0, 0}
};
CameraSmoothing CameraEyeSmoothing = {
    CAMERA_EYE_SMOOTH_SHIFT, CAMERA_SMOOTH_ACCELERATION, 0, {0, 0, 0, 0}
};
