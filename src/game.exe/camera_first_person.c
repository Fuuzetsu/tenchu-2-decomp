#include "camera.h"
#include "actor_control.h"

void MakeFirstPersonCameraDifference(GsRVIEW2 *difference)
{
    /* Unaccessed retail storage at SP+0x10..0x1f. Original type and
     * purpose are unknown. The target view starts at SP+0x20. */
    unsigned char unused_stack[16];
    GsRVIEW2 target;
    VECTOR anchor, probe;
    SVECTOR view;
    short dx, dy;
    int forward_x, forward_z, i, height;

    dx = dy = 0;
    if (CameraActor->pad.buttons & PAD_UP)
        dy = -CAMERA_LOOK_STEP;
    if (CameraActor->pad.buttons & PAD_DOWN)
        dy = CAMERA_LOOK_STEP;
    if (CameraActor->pad.buttons & PAD_LEFT)
        dx = -CAMERA_LOOK_STEP;
    if (CameraActor->pad.buttons & PAD_RIGHT)
        dx = CAMERA_LOOK_STEP;
    CameraAimPitch -= dy;
    CameraAimYaw += dx;
    if (CameraAimPitch > CAMERA_LOOK_PITCH_MAX)
        CameraAimPitch = CAMERA_LOOK_PITCH_MAX;
    else if (CameraAimPitch < CAMERA_LOOK_PITCH_MIN)
        CameraAimPitch = CAMERA_LOOK_PITCH_MIN;
    if (CameraAimYaw > CAMERA_LOOK_YAW_LIMIT)
        CameraAimYaw = CAMERA_LOOK_YAW_LIMIT;
    else if (CameraAimYaw < -CAMERA_LOOK_YAW_LIMIT)
        CameraAimYaw = -CAMERA_LOOK_YAW_LIMIT;

    forward_x = rsin(CameraActor->rotation->vy) * CAMERA_LOOK_FORWARD_OFFSET >> 12;
    forward_z = rcos(CameraActor->rotation->vy) * CAMERA_LOOK_FORWARD_OFFSET >> 12;
    setVector(&view, 0, 0, CAMERA_LOOK_HALF_SPAN);
    RotateVectorS(&view, CameraActor->rotation->vx + CameraAimPitch,
        CameraActor->rotation->vy + CameraAimYaw, CameraActor->rotation->vz);
    anchor.vx = CameraActor->position->vx;
    anchor.vz = CameraActor->position->vz;
    /* The unsigned range includes every action from surface swimming up to
     * the jump-state boundary, including unused action IDs in that range. */
    if ((unsigned short)CameraActor->motion.action - (unsigned int)ACTOR_ACTION_WATER_SURFACE <
        ACTOR_ACTION_JUMP_BASE - ACTOR_ACTION_WATER_SURFACE) {
        if (CurrentCharacter != ACTOR_KIND_TATSUMARU)
            anchor.vy = CameraActor->position->vy - CAMERA_WATER_ANCHOR_HEIGHT;
        else
            anchor.vy = CameraActor->position->vy - CAMERA_TATSUMARU_WATER_ANCHOR_HEIGHT;
    } else {
        if (CurrentCharacter != ACTOR_KIND_TATSUMARU)
            anchor.vy = CameraActor->position->vy - CAMERA_ANCHOR_HEIGHT;
        else
            anchor.vy = CameraActor->position->vy - CAMERA_TATSUMARU_ANCHOR_HEIGHT;
    }
    if (CameraActor->motion.action != ACTOR_ACTION_LEDGE_HANG) {
        PushCameraFromWalls(&anchor, 1000);
        anchor.vx -= forward_x;
        anchor.vz -= forward_z;
    } else {
        anchor.vx += forward_x;
        anchor.vz += forward_z;
    }
    probe = anchor;
    for (i = 0; i < CAMERA_LOOK_PROBE_COUNT; i++) {
        height = GetTerrainHeight(probe.vx, probe.vy, probe.vz,
            TERRAIN_HEIGHT_UNCACHED);
        if (height == TERRAIN_MISSING &&
            (TerrainLastNode->material & TERRAIN_CLASS_MASK) == TERRAIN_BLOCKER)
            break;
        probe.vy -= CAMERA_LOOK_PROBE_STEP;
    }
    if (view.vy > 0) {
        anchor.vy -= view.vy + (short)(view.vy / 3);
        if (height == TERRAIN_MISSING &&
            (TerrainLastNode->material & TERRAIN_CLASS_MASK) == TERRAIN_BLOCKER) {
            height = TerrainLastNode->y * 10;
            if ((TerrainMaterial & TERRAIN_BLOCKER) && height < CameraActor->position->vy &&
                anchor.vy - height < 500) {
                anchor.vy = height + 500;
                anchor.vx += forward_x * 3 >> 1;
                anchor.vz += forward_z * 3 >> 1;
            }
        }
    } else {
        anchor.vy += view.vy >> 2;
        if (height == TERRAIN_MISSING &&
            (TerrainLastNode->material & TERRAIN_CLASS_MASK) == TERRAIN_BLOCKER) {
            height = TerrainLastNode->y * 10;
            if ((TerrainMaterial & TERRAIN_BLOCKER) && height < CameraActor->position->vy) {
                if (anchor.vy < height + 1000)
                    anchor.vy = height + 1000;
            }
        }
    }
    target.vrx = anchor.vx - view.vx;
    target.vry = anchor.vy - view.vy;
    target.vrz = anchor.vz - view.vz;
    target.vpx = anchor.vx + view.vx;
    target.vpy = anchor.vy + view.vy;
    target.vpz = anchor.vz + view.vz;
    difference->vrx = (target.vrx - CameraReferenceView.vrx) / 4;
    difference->vry = (target.vry - CameraReferenceView.vry) / 4;
    difference->vrz = (target.vrz - CameraReferenceView.vrz) / 4;
    difference->vpx = (target.vpx - CameraReferenceView.vpx) / 8;
    difference->vpy = (target.vpy - CameraReferenceView.vpy) / 8;
    difference->vpz = (target.vpz - CameraReferenceView.vpz) / 8;
}
