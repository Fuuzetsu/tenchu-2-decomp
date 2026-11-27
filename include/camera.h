#ifndef TENCHU2_CAMERA_H
#define TENCHU2_CAMERA_H

#include "graphics.h"
#include "geometry.h"

enum CameraView {
    CAMERA_NORMAL = 0,
    CAMERA_READY = 1,
    CAMERA_CLIMB = 2,
    CAMERA_CROUCH = 4,
    CAMERA_LOOK = 6,
    CAMERA_DAMAGE = 7,
    CAMERA_HANG = 8,
    CAMERA_WALL_LEFT = 9,
    CAMERA_WALL_RIGHT = 10,
    CAMERA_PEEK_LEFT = 11,
    CAMERA_PEEK_RIGHT = 12,
    CAMERA_SWIM = 13,
    CAMERA_FALL = 14,
    CAMERA_STEALTH = 15,
    CAMERA_DEATH = 16,
    CAMERA_HOLD = 17,
    CAMERA_WAIT_RECOVERY = 19,
    CAMERA_ITEM_AIM = 20,
    CAMERA_REVERSE = 21,
    CAMERA_FREEZE = 22
};

typedef struct CameraPose {
    SVECTOR points[4];
} CameraPose;

typedef struct CameraSmoothing {
    /* Maximum step is remaining distance >> shift; speed then accelerates. */
    short shift, acceleration, speed;
    SVECTOR previous;
} CameraSmoothing;

extern enum CameraView CameraMode;
/* Saved while entering item aim, then restored by actor/item control. */
extern enum CameraView PreviousCameraMode;
/* Mode at the end of the preceding camera update. */
extern enum CameraView CameraLastMode;
extern short CameraAimYaw;
extern short CameraAimPitch;
extern short CameraSnap;
extern GsRVIEW2 CameraReferenceView;
extern CameraSmoothing CameraLookSmoothing, CameraEyeSmoothing;
extern VECTOR StealthCameraOrigins[][3];
extern SVECTOR StealthCameraPoses[][4][4];
extern int CameraEyeXHistory[3], CameraEyeYHistory[3], CameraEyeZHistory[3];
extern int CameraOrbitAngle, CameraHoldTicks;
extern short CameraDeathStyle, CameraHeldYaw, CameraHeldAction;
extern CameraPose CameraPoses[][2];
extern enum CameraView CameraIdleModes[], CameraReadyModes[];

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
void UpdateCamera(void);
void InitCamera(struct Actor *actor);

#endif
