#include "camera.h"
#include "actor_control.h"

int SolveCameraPlacement(SVECTOR *rotation, SVECTOR *pose, GsRVIEW2 *difference)
{
    GsRVIEW2 target;
    VECTOR points[CAMERA_POINT_COUNT];
    /* Unaccessed retail storage at SP+0x70..0x7f. Original type and
     * purpose are unknown. */
    unsigned char unused_stack[16];
    int fraction = 4096;
    int height;

    TransformCameraEndpoints(rotation, pose, points, 1);
    if (CameraMode == CAMERA_STEALTH) {
        target.vpx = points[CAMERA_EYE_FAR].vx;
        target.vpy = points[CAMERA_EYE_FAR].vy;
        target.vpz = points[CAMERA_EYE_FAR].vz;
        target.vrx = points[CAMERA_LOOK_FAR].vx;
        target.vry = points[CAMERA_LOOK_FAR].vy;
        target.vrz = points[CAMERA_LOOK_FAR].vz;
    } else {
        fraction = ClipCameraRay(&points[CAMERA_EYE_NEAR], &points[CAMERA_EYE_FAR],
                                 CameraEyeVector(&target));
        target.vrx = ((points[CAMERA_LOOK_FAR].vx - points[CAMERA_LOOK_NEAR].vx) * fraction >> 12) + points[CAMERA_LOOK_NEAR].vx;
        target.vry = ((points[CAMERA_LOOK_FAR].vy - points[CAMERA_LOOK_NEAR].vy) * fraction >> 12) + points[CAMERA_LOOK_NEAR].vy;
        target.vrz = ((points[CAMERA_LOOK_FAR].vz - points[CAMERA_LOOK_NEAR].vz) * fraction >> 12) + points[CAMERA_LOOK_NEAR].vz;
    }
    if (fraction > 1023)
        PushCameraFromWalls(CameraEyeVector(&target), 500);
    TerrainCurrentNode = 0;
    height = GetTerrainHeight(target.vpx, target.vpy, target.vpz,
        TERRAIN_HEIGHT_UNCACHED);
    if (height != TERRAIN_MISSING &&
        (TerrainMaterial & TERRAIN_CLASS_MASK) == TERRAIN_GROUND &&
        TerrainCurrentNode->y * 10 != CameraActor->position->vy &&
        height - target.vpy < 701) {
        target.vpy -= 1000;
        target.vry += 500;
    }
    /* Stealth returns an absolute view; other modes return movement deltas. */
    if (CameraMode != CAMERA_STEALTH)
        MakeCameraDifference(&CameraReferenceView, &target, difference);
    else
        *difference = target;
    if (CameraSnap != CAMERA_SNAP && CameraMode != CAMERA_STEALTH) {
        /* Snaps/stealth leave this history untouched. The signed second
         * difference below preserves the original arithmetic and rounding. */
        CameraEyeXHistory[0] = CameraEyeXHistory[1];
        CameraEyeXHistory[1] = CameraEyeXHistory[2];
        CameraEyeXHistory[2] = difference->vpx;
        CameraEyeYHistory[0] = CameraEyeYHistory[1];
        CameraEyeYHistory[1] = CameraEyeYHistory[2];
        CameraEyeYHistory[2] = difference->vpy;
        CameraEyeZHistory[0] = CameraEyeZHistory[1];
        CameraEyeZHistory[1] = CameraEyeZHistory[2];
        CameraEyeZHistory[2] = difference->vpz;
        difference->vpx = CameraEyeXHistory[1] +
            ((CameraEyeXHistory[0] - CameraEyeXHistory[1] * 2 + CameraEyeXHistory[2]) >> 2);
        difference->vpy = CameraEyeYHistory[1] +
            ((CameraEyeYHistory[0] - CameraEyeYHistory[1] * 2 + CameraEyeYHistory[2]) >> 2);
        difference->vpz = CameraEyeZHistory[1] +
            ((CameraEyeZHistory[0] - CameraEyeZHistory[1] * 2 + CameraEyeZHistory[2]) >> 2);
    }
    return fraction;
}
