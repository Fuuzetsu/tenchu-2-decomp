#include "camera.h"
#include "actor_control.h"

void TransformCameraEndpoints(SVECTOR *rotation, SVECTOR *pose, VECTOR *points,
                              int preferred)
{
    SVECTOR *angles = (SVECTOR *)0x1f800010;
    MATRIX *matrix = (MATRIX *)0x1f800020;
    VECTOR *origin;
    int index, x, z, offset_x, offset_z;
    /* Unaccessed retail storage at SP+0x10..0x1f. Its original type and
     * purpose are unknown. The transform flag follows at SP+0x20. */
    unsigned char unused_stack[16];
    long flags;

    if (CameraMode != CAMERA_STEALTH) {
        index = 0;
        if (CameraMode == CAMERA_NORMAL)
            index = GetActorTerrainPitch(CameraActor);
        angles->vx = rotation->vx + index;
        angles->vy = rotation->vy;
        angles->vz = rotation->vz;
        RotMatrixYXZ(angles, matrix);
        matrix->t[0] = CameraActor->position->vx;
        if (CurrentCharacter != ACTOR_KIND_TATSUMARU || CameraMode == CAMERA_SWIM)
            matrix->t[1] = CameraActor->position->vy - CAMERA_ANCHOR_HEIGHT;
        else
            matrix->t[1] = CameraActor->position->vy - CAMERA_TATSUMARU_ANCHOR_HEIGHT;
        matrix->t[2] = CameraActor->position->vz;
    } else {
        index = 0;
        if (CurrentCharacter < STEALTH_CAMERA_CHARACTER_COUNT)
            index = CurrentCharacter;
        if (CameraActor->target) {
            angles->vx = CameraActor->target->rotation->vx;
            angles->vy = CameraActor->target->rotation->vy;
            angles->vz = CameraActor->target->rotation->vz;
            offset_x = StealthCameraOrigins[CameraActor->motion.action & 7][index].vx;
            offset_z = StealthCameraOrigins[CameraActor->motion.action & 7][index].vz;
            x = (offset_x * rcos(CameraActor->target->rotation->vy) >> 12) -
                (offset_z * rsin(CameraActor->target->rotation->vy) >> 12);
            z = (offset_z * rcos(CameraActor->target->rotation->vy) >> 12) +
                (offset_x * rsin(CameraActor->target->rotation->vy) >> 12);
            RotMatrixYXZ(angles, matrix);
            origin = GetModelWorldPoint(&CameraActor->target->model->parts[0].coord, 0);
            matrix->t[0] = origin->vx + x;
            matrix->t[1] = origin->vy +
                StealthCameraOrigins[CameraActor->motion.action & 7][index].vy;
            matrix->t[2] = origin->vz - z;
        } else if (!preferred && CameraActor->kind == ACTOR_KIND_SEKIYA) {
            angles->vx = rotation->vx;
            angles->vy = rotation->vy;
            angles->vz = rotation->vz;
            RotMatrixYXZ(angles, matrix);
            origin = GetModelWorldPoint(&CameraActor->model->parts[0].coord, 0);
            matrix->t[0] = origin->vx;
            matrix->t[1] = origin->vy;
            matrix->t[2] = origin->vz;
        } else {
            angles->vx = rotation->vx;
            angles->vy = rotation->vy;
            angles->vz = rotation->vz;
            offset_x = StealthCameraOrigins[CameraActor->motion.action & 7][index].vx;
            offset_z = StealthCameraOrigins[CameraActor->motion.action & 7][index].vz;
            x = (offset_x * rcos(rotation->vy) >> 12) -
                (offset_z * rsin(rotation->vy) >> 12);
            z = (offset_z * rcos(rotation->vy) >> 12) +
                (offset_x * rsin(rotation->vy) >> 12);
            RotMatrixYXZ(angles, matrix);
            origin = GetModelWorldPoint(&CameraActor->model->parts[0].coord, 0);
            matrix->t[0] = origin->vx + x;
            matrix->t[1] = origin->vy +
                StealthCameraOrigins[CameraActor->motion.action & 7][index].vy;
            matrix->t[2] = origin->vz - z;
        }
    }
    SetRotMatrix(matrix);
    SetTransMatrix(matrix);
    RotTrans(pose, points, &flags);
    RotTrans(pose + CAMERA_LOOK_FAR, points + CAMERA_LOOK_FAR, &flags);
    RotTrans(pose + CAMERA_EYE_NEAR, points + CAMERA_EYE_NEAR, &flags);
    RotTrans(pose + CAMERA_EYE_FAR, points + CAMERA_EYE_FAR, &flags);
}
