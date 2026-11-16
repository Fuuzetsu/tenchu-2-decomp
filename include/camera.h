#ifndef TENCHU2_CAMERA_H
#define TENCHU2_CAMERA_H

#include "graphics.h"

enum CameraView {
    CAMERA_NORMAL = 0,
    CAMERA_WALL_LEFT = 9,
    CAMERA_WALL_RIGHT = 10,
    CAMERA_PEEK_LEFT = 11,
    CAMERA_PEEK_RIGHT = 12
};

extern enum CameraView CameraMode;
extern enum CameraView PreviousCameraMode;
extern short CameraAimYaw;
extern short CameraSnap;
extern GsRVIEW2 CameraReferenceView;

#endif
