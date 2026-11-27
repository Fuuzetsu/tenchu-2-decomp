/* Candidate: eight stack instructions differ; the retail frame is 16 bytes larger.
 * The mode-15 copy retains the original unwritten view words. */
#include "camera.h"
#include "actor_control.h"

int SolveCameraPlacement(SVECTOR *rotation, SVECTOR *pose, GsRVIEW2 *difference)
{
    GsRVIEW2 target;
    VECTOR points[4];
    int fraction = 4096;
    int height;

    TransformCameraEndpoints(rotation, pose, points, 1);
    if (CameraMode == CAMERA_STEALTH) {
        target.vpx = points[3].vx;
        target.vpy = points[3].vy;
        target.vpz = points[3].vz;
        target.vrx = points[1].vx;
        target.vry = points[1].vy;
        target.vrz = points[1].vz;
    } else {
        fraction = ClipCameraRay(&points[2], &points[3], (VECTOR *)&target);
        target.vrx = ((points[1].vx - points[0].vx) * fraction >> 12) + points[0].vx;
        target.vry = ((points[1].vy - points[0].vy) * fraction >> 12) + points[0].vy;
        target.vrz = ((points[1].vz - points[0].vz) * fraction >> 12) + points[0].vz;
    }
    if (fraction > 1023)
        PushCameraFromWalls((VECTOR *)&target, 500);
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
    if (CameraMode != CAMERA_STEALTH)
        MakeCameraDifference(&CameraReferenceView, &target, difference);
    else
        *difference = target;
    if (CameraSnap != 1 && CameraMode != CAMERA_STEALTH) {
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
