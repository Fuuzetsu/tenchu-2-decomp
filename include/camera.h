#ifndef TENCHU2_CAMERA_H
#define TENCHU2_CAMERA_H

#include "graphics.h"
#include "geometry.h"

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

struct Actor;
int GetActorTerrainPitch(struct Actor *actor);
void PushCameraFromWalls(VECTOR *position, int margin);

#endif
