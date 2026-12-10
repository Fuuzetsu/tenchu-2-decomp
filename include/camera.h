#ifndef TENCHU2_CAMERA_H
#define TENCHU2_CAMERA_H

#include "graphics.h"
#include "geometry.h"

enum CameraView {
    CAMERA_NORMAL = 0,
    CAMERA_BACKWARD = 1,
    CAMERA_TURN = 2,
    CAMERA_FORWARD = 3,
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

enum CameraPoint {
    CAMERA_LOOK_NEAR,
    CAMERA_LOOK_FAR,
    CAMERA_EYE_NEAR,
    CAMERA_EYE_FAR,
    CAMERA_POINT_COUNT
};

/* Most pose rows share their mode index. Water hiding uses row 15 while the
 * control mode is CAMERA_SWIM; stealth instead uses StealthCameraPoses. */
enum { CAMERA_POSE_WATER_HIDE = 15 };

enum CameraInterpolation {
    CAMERA_SMOOTH = 0,
    CAMERA_SNAP = 1
};

enum CameraDeathMotion {
    CAMERA_DEATH_ZOOM = 0,
    CAMERA_DEATH_ORBIT = 1
};

enum {
    CAMERA_POSE_COUNT = 22,
    CAMERA_POSE_VARIANT_COUNT = 2,
    CAMERA_EYE_HISTORY_COUNT = 3,
    STEALTH_CAMERA_STYLE_COUNT = 7,
    STEALTH_CAMERA_CHARACTER_COUNT = 3,
    STEALTH_CAMERA_FALLBACK = STEALTH_CAMERA_CHARACTER_COUNT,
    STEALTH_CAMERA_VARIANT_COUNT = STEALTH_CAMERA_CHARACTER_COUNT + 1,
    CAMERA_LOOK_SMOOTH_SHIFT = 2,
    CAMERA_EYE_SMOOTH_SHIFT = 4,
    CAMERA_SMOOTH_ACCELERATION = 14,
    CAMERA_BACKWARD_ACCELERATION = 24,
    CAMERA_NO_HELD_ACTION = -1,
    CAMERA_LOOK_STEP = 35,
    CAMERA_LOOK_YAW_LIMIT = 1024,
    CAMERA_LOOK_PITCH_MAX = 910,
    CAMERA_LOOK_PITCH_MIN = -796
};

/* Actor-relative anchor heights before applying the pose/look vector. The
 * first-person water-action range and the chase camera's SWIM mode are separate
 * selectors: SWIM uses the ordinary anchor height even for Tatsumaru. */
enum {
    CAMERA_ANCHOR_HEIGHT = 1550,
    CAMERA_TATSUMARU_ANCHOR_HEIGHT = 1850,
    CAMERA_WATER_ANCHOR_HEIGHT = 400,
    CAMERA_TATSUMARU_WATER_ANCHOR_HEIGHT = 700,
    CAMERA_LOOK_FORWARD_OFFSET = 600,
    /* Eye and reference points lie on opposite sides of this view vector. */
    CAMERA_LOOK_HALF_SPAN = 1800,
    CAMERA_LOOK_PROBE_COUNT = 15,
    CAMERA_LOOK_PROBE_STEP = 200
};

typedef struct CameraPose {
    SVECTOR points[CAMERA_POINT_COUNT];
} CameraPose;

typedef struct CameraSmoothing {
    /* Maximum step is remaining distance >> distance_shift. */
    short distance_shift, acceleration, speed;
    /* Previous requested displacement, narrowed to signed 16-bit axes. */
    SVECTOR previous_delta;
} CameraSmoothing;

/* The eye/look triples are twelve bytes apart. XYZ operations stay within
 * each triple; a whole VECTOR copy also includes the following vrx/rz word. */
static inline VECTOR *CameraEyeVector(GsRVIEW2 *view)
{
    return (VECTOR *)view;
}

static inline VECTOR *CameraLookVector(GsRVIEW2 *view)
{
    return (VECTOR *)&view->vrx;
}

extern enum CameraView CameraMode;
/* Saved while entering item aim, then restored by actor/item control. */
extern enum CameraView PreviousCameraMode;
/* Mode at the end of the preceding camera update. */
extern enum CameraView CameraLastMode;
extern short CameraAimYaw;
extern short CameraAimPitch;
/* Only exact value 1 bypasses smoothing; some update paths retain the request. */
extern short CameraSnap;
extern GsRVIEW2 CameraReferenceView;
extern CameraSmoothing CameraLookSmoothing, CameraEyeSmoothing;
extern VECTOR StealthCameraOrigins[][STEALTH_CAMERA_CHARACTER_COUNT];
extern SVECTOR StealthCameraPoses[][STEALTH_CAMERA_VARIANT_COUNT][CAMERA_POINT_COUNT];
extern int CameraEyeXHistory[CAMERA_EYE_HISTORY_COUNT];
extern int CameraEyeYHistory[CAMERA_EYE_HISTORY_COUNT];
extern int CameraEyeZHistory[CAMERA_EYE_HISTORY_COUNT];
extern int CameraOrbitAngle, CameraHoldTicks;
extern short CameraDeathStyle, CameraHeldYaw, CameraHeldAction;
extern CameraPose CameraPoses[][CAMERA_POSE_VARIANT_COUNT];
extern enum CameraView CameraIdleModes[], CameraReadyModes[];

struct Actor;
int GetActorTerrainPitch(struct Actor *actor);
void PushCameraFromWalls(VECTOR *position, int margin);
void SmoothCameraVector(VECTOR *source, VECTOR *target, VECTOR *difference,
                        CameraSmoothing *info);
void MakeCameraDifference(GsRVIEW2 *source, GsRVIEW2 *target, GsRVIEW2 *difference);
void TransformCameraEndpoints(SVECTOR *rotation, SVECTOR *pose, VECTOR *points,
                              int preferred);
/* Mutates both endpoints and returns an unclamped 12-bit interpolation fraction. */
int ClipCameraRay(VECTOR *near, VECTOR *far, VECTOR *result);
int SolveCameraPlacement(SVECTOR *rotation, SVECTOR *pose, GsRVIEW2 *difference);
void MakeFirstPersonCameraDifference(GsRVIEW2 *difference);
void SelectStealthCamera(GsRVIEW2 *difference, int preferred);
void UpdateCamera(void);
void InitCamera(struct Actor *actor);

#endif
