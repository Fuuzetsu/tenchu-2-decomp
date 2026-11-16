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

typedef struct CameraSmoothing {
    short shift, acceleration, speed;
    SVECTOR previous;
} CameraSmoothing;

extern enum CameraView CameraMode;
extern enum CameraView PreviousCameraMode;
extern short CameraAimYaw;
extern short CameraAimPitch;
extern short CameraSnap;
extern GsRVIEW2 CameraReferenceView;
extern CameraSmoothing CameraLookSmoothing, CameraEyeSmoothing;
extern VECTOR StealthCameraOrigins[][3];
extern SVECTOR StealthCameraPoses[][4][4];
extern int CameraEyeXHistory[3], CameraEyeYHistory[3], CameraEyeZHistory[3];

struct Actor;
int GetActorTerrainPitch(struct Actor *actor);
void PushCameraFromWalls(VECTOR *position, int margin);
void SmoothCameraVector(VECTOR *source, VECTOR *target, VECTOR *difference,
                        CameraSmoothing *info);
void MakeCameraDifference(GsRVIEW2 *source, GsRVIEW2 *target, GsRVIEW2 *difference);
void TransformCameraEndpoints(SVECTOR *rotation, SVECTOR *pose, VECTOR *points,
                              int preferred);
int ClipCameraRay(VECTOR *near, VECTOR *far, VECTOR *result);
int SolveCameraPlacement(SVECTOR *rotation, SVECTOR *pose, GsRVIEW2 *difference);
void MakeFirstPersonCameraDifference(GsRVIEW2 *difference);
void SelectStealthCamera(GsRVIEW2 *difference, int preferred);

#endif
