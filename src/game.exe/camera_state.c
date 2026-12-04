#include "camera.h"

int CameraOrbitAngle = 0;
int CameraHoldTicks = 0;
enum CameraView CameraLastMode = CAMERA_NORMAL;
short CameraDeathStyle = CAMERA_DEATH_ZOOM;
short CameraHeldYaw = 0;
enum CameraView CameraMode = CAMERA_NORMAL;
short CameraAimPitch = 0;
short CameraAimYaw = 0;
short CameraSnap = CAMERA_SMOOTH;
struct Actor *CameraActor = 0;
enum CameraView PreviousCameraMode = CAMERA_NORMAL;
