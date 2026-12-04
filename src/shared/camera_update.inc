#include "camera.h"
#include "actor_control.h"

void UpdateCamera(void)
{
    CameraPose pose;
    GsRVIEW2 difference;
    VECTOR origin;
    SVECTOR rotation;
    SVECTOR left = { 750, 0, -750, 0 };
    SVECTOR right = { -750, 0, -750, 0 };
    /* Retail reserves SP+0x78..0x87 without accesses. Original type and
     * purpose are unknown; this declaration represents that storage. */
    unsigned char unused_stack[16];
    VECTOR *hit;
    int selection;
    int drawn, front_left, front_right, back_left, back_right;
    int underwater, action, pose_index;
    short held_yaw;
    int eye_x, eye_y;

    selection = 0;
    drawn = (int)(CameraActor->flags & ACTOR_WEAPON_DRAWN) >> 6;
    if ((CameraActor->pad.buttons & PAD_LOOK) &&
        CameraMode != CAMERA_ITEM_AIM && CameraMode != CAMERA_WAIT_RECOVERY &&
        CameraMode != CAMERA_DAMAGE && CameraMode != CAMERA_DEATH &&
        CameraMode != CAMERA_FREEZE && CameraSnap == 0 &&
        (CameraActor->motion.action & 0xff00) != ACTOR_ACTION_HURT_BASE)
        CameraMode = CAMERA_LOOK;

    if (CameraMode == CAMERA_LOOK || CameraMode == CAMERA_ITEM_AIM) {
        if (CameraLastMode == CAMERA_PEEK_RIGHT)
            CameraAimYaw = -1024;
        else if (CameraLastMode == CAMERA_PEEK_LEFT)
            CameraAimYaw = 1024;
        else if (CameraMode == CAMERA_LOOK && CameraLastMode != CAMERA_LOOK)
            CameraAimYaw = 0;
        MakeFirstPersonCameraDifference(&difference);
        if (CameraActor->motion.action == ACTOR_ACTION_FALL)
            CameraMode = CAMERA_FALL;
        else if ((CameraActor->motion.action & 0xff00) == ACTOR_ACTION_HURT_BASE)
            CameraMode = CAMERA_DAMAGE;
        else if ((CameraActor->motion.action & 0xff00) == ACTOR_ACTION_DEATH_BASE) {
            CameraMode = CAMERA_DEATH;
            CameraDeathStyle = 0;
            CameraHoldTicks = 0;
        } else if (!(CameraActor->pad.buttons & PAD_LOOK) && CameraMode == CAMERA_LOOK)
            CameraMode = CAMERA_NORMAL;
        goto apply;
    } else if (CameraMode == CAMERA_REVERSE) {
        /* Trial reaches apply with the existing, unwritten local words. */
#if !TRIAL_CAMERA
        rotation.vx = CameraActor->rotation->vx;
        rotation.vy = CameraActor->rotation->vy + 2048;
        rotation.vz = CameraActor->rotation->vz;
        CameraSnap = 1;
        CameraMode = CAMERA_HOLD;
        CameraHeldAction = -1;
        CameraHoldTicks = 35;
        SolveCameraPlacement(&rotation, CameraPoses[2][drawn].points, &difference);
#endif
        goto apply;
    } else if (CameraMode == CAMERA_FREEZE) {
#if TRIAL_CAMERA
        /* Trial picks a fixed view only on entry and drops the actor target. */
        if (CameraLastMode != CAMERA_FREEZE) {
            SetModelColorEffect(0);
            CameraSnap = 1;
            CameraMode = CAMERA_STEALTH;
            CameraActor->target = 0;
            SelectStealthCamera(&difference, 0);
            CameraReferenceView.vrx = difference.vrx;
            CameraReferenceView.vry = difference.vry;
            CameraReferenceView.vrz = difference.vrz;
            CameraReferenceView.vpx = difference.vpx;
            CameraReferenceView.vpy = difference.vpy;
            CameraReferenceView.vpz = difference.vpz;
            CameraMode = CAMERA_FREEZE;
            GsSetRefView2(&CameraReferenceView);
            CameraLastMode = CameraMode;
            return;
        }
        goto stationary;
#else
        difference.vpx = difference.vpy = difference.vpz =
            difference.vrx = difference.vry = difference.vrz = 0;
        SetModelColorEffect(0);
        goto apply;
#endif
    } else if (CameraMode == CAMERA_WAIT_RECOVERY) {
        difference.vpx = difference.vpy = difference.vpz =
            difference.vrx = difference.vry = difference.vrz = 0;
        if (CameraActor->health > 0 &&
            (CameraActor->motion.action == ACTOR_ACTION_FALL || CameraActor->motion.action >= ACTOR_ACTION_HURT_LAUNCH_BACKWARD))
            CameraMode = CAMERA_NORMAL;
        goto apply;
    } else if (CameraMode == CAMERA_DEATH) {
#if TRIAL_CAMERA
        /* Trial omits campaign death zoom/orbit and uses the actor-kind pose. */
        if (CameraActor->kind - 0x10U >= 2)
            SolveCameraPlacement(CameraActor->rotation, CameraPoses[16][drawn].points,
                &difference);
        else
            SolveCameraPlacement(CameraActor->rotation, CameraPoses[14][0].points,
                &difference);
#else
        if (CameraDeathStyle == 0) {
            if (CameraActor->health < 1 && CameraActor->motion.count == 0) {
                CameraReferenceView.rz += 4096;
                CameraHoldTicks++;
                pose = CameraPoses[7][drawn];
                pose.points[3].vy += (unsigned short)CameraHoldTicks * 8;
                pose.points[3].vz -= (unsigned short)CameraHoldTicks * 8;
                SolveCameraPlacement(CameraActor->rotation, pose.points, &difference);
            } else
                SolveCameraPlacement(CameraActor->rotation, CameraPoses[7][drawn].points,
                    &difference);
        } else {
            if (CameraActor->health < 1 && CameraActor->motion.count == 0) {
                rotation.vx = CameraActor->rotation->vx;
                CameraOrbitAngle += 8;
                rotation.vy = CameraActor->rotation->vy + CameraOrbitAngle;
                rotation.vz = CameraActor->rotation->vz;
                SolveCameraPlacement(&rotation, CameraPoses[16][drawn].points, &difference);
            } else
                SolveCameraPlacement(CameraActor->rotation, CameraPoses[16][drawn].points,
                    &difference);
        }
#endif
        goto apply;
    } else if (CameraMode == CAMERA_HOLD) {
        if (CameraHeldAction != CameraActor->motion.action) {
            if (CameraHeldAction == ACTOR_ACTION_JUMP_TURN &&
                CameraHeldYaw == CameraActor->rotation->vy) {
                CameraMode = CAMERA_NORMAL;
                CameraHoldTicks = 0;
            }
            CameraHeldAction = -1;
            if ((CameraActor->motion.action & 0xff00) == ACTOR_ACTION_ATTACK_BASE) {
                CameraHeldAction = CameraActor->motion.action;
                CameraHoldTicks = 1;
            } else if (CameraActor->motion.action != ACTOR_ACTION_NORMAL_IDLE &&
                CameraActor->motion.action != ACTOR_ACTION_READY_IDLE &&
                CameraActor->motion.action != ACTOR_ACTION_READY_GUARD &&
                CameraActor->motion.action != ACTOR_ACTION_FALL && CameraActor->motion.action != ACTOR_ACTION_LAND &&
                CameraActor->motion.action != ACTOR_ACTION_JUMP_WALL_REBOUND &&
                CameraActor->motion.action != ACTOR_ACTION_TELEPORT &&
                CameraActor->motion.action != ACTOR_ACTION_CROUCH_IDLE)
                CameraHoldTicks = 0;
            if (CameraActor->motion.action != ACTOR_ACTION_FALL)
                CameraHoldTicks--;
            if (CameraHoldTicks < 0 || CameraActor->motion.action == ACTOR_ACTION_JUMP_TURN ||
                CameraActor->motion.action == ACTOR_ACTION_CROUCH_TURN ||
                CameraActor->motion.action == ACTOR_ACTION_ATTACK_TURN_BACK) {
                if (CameraMode == CAMERA_NORMAL)
                    return;
                CameraMode = CAMERA_NORMAL;
                rotation.vx = CameraActor->position->vx - CameraReferenceView.vpx +
                    CameraActor->position->vx - CameraReferenceView.vrx;
                rotation.vy = CameraReferenceView.vpy - CameraReferenceView.vry;
                rotation.vz = CameraActor->position->vz - CameraReferenceView.vpz +
                    CameraActor->position->vz - CameraReferenceView.vrz;
                CameraHeldAction = -1;
                setVector(&origin, CameraReferenceView.vrx, CameraReferenceView.vry,
                    CameraReferenceView.vrz);
                hit = TraverseTerrainRay(&origin, &rotation, 0);
                if (hit) {
                    setVector((VECTOR *)&CameraReferenceView, hit->vx, hit->vy, hit->vz);
                } else {
                    eye_x = CameraActor->position->vx;
                    eye_y = CameraReferenceView.vpy;
                    setVector((VECTOR *)&CameraReferenceView,
                        eye_x - CameraReferenceView.vpx + eye_x,
                        eye_y,
                        CameraActor->position->vz - CameraReferenceView.vpz + CameraActor->position->vz);
                }
                GsSetRefView2(&CameraReferenceView);
                return;
            }
        }
        rotation.vx = CameraActor->rotation->vx;
        held_yaw = CameraActor->rotation->vy;
        rotation.vy = held_yaw + 2048;
        rotation.vz = CameraActor->rotation->vz;
        if (CameraActor->motion.action == ACTOR_ACTION_ATTACK_TURN_BACK ||
            CameraActor->motion.action == ACTOR_ACTION_JUMP_TURN ||
            CameraActor->motion.action == ACTOR_ACTION_CROUCH_TURN ||
            CameraActor->motion.action == ACTOR_ACTION_UNDERWATER_TURN)
            rotation.vy = held_yaw;
        SolveCameraPlacement(&rotation, CameraPoses[17][drawn].points, &difference);
        goto apply;
    }

    if ((CameraActor->motion.action & 0xfff0) == ACTOR_ACTION_STEALTH_BASE) {
        if (CameraMode != CAMERA_STEALTH) {
            CameraMode = CAMERA_STEALTH;
            CameraSnap = 1;
            SelectStealthCamera(&difference, 1);
            CameraReferenceView.vrx = difference.vrx;
            CameraReferenceView.vry = difference.vry;
            CameraReferenceView.vrz = difference.vrz;
            CameraReferenceView.vpx = difference.vpx;
            CameraReferenceView.vpy = difference.vpy;
            CameraReferenceView.vpz = difference.vpz;
            GsSetRefView2(&CameraReferenceView);
            CameraLastMode = CameraMode;
            return;
        }
#if TRIAL_CAMERA
stationary:
#endif
        difference.vpx = difference.vpy = difference.vpz = 0;
        difference.vrx = difference.vry = difference.vrz = 0;
        goto apply;
    }
    if ((CameraActor->motion.action & 0xff00) == ACTOR_ACTION_WATER_BASE) {
        CameraAimPitch = CameraAimYaw = 0;
        if (CameraActor->motion.action == ACTOR_ACTION_WATER_HIDE) {
            pose_index = 15;
            CameraMode = CAMERA_SWIM;
            SolveCameraPlacement(CameraActor->rotation, CameraPoses[pose_index][0].points, &difference);
        } else if (CameraActor->motion.action <= ACTOR_ACTION_WATER_WADE_BACKWARD) {
            CameraMode = CAMERA_NORMAL;
            SolveCameraPlacement(CameraActor->rotation, CameraPoses[0][drawn].points, &difference);
        } else {
            CameraMode = CAMERA_SWIM;
            selection = CameraActor->motion.action >= ACTOR_ACTION_WATER_DIVE;
            SolveCameraPlacement(CameraActor->rotation, CameraPoses[CameraMode][selection].points,
                &difference);
            CameraSnap = 0;
            if (CameraActor->motion.action == ACTOR_ACTION_UNDERWATER_TURN) {
                CameraMode = CAMERA_HOLD;
                CameraHoldTicks = 1;
                CameraHeldAction = CameraActor->motion.action;
            }
        }
        goto apply;
    }

    CameraAimPitch = CameraAimYaw = 0;
    action = CameraActor->motion.action;
    switch (action & 0xff00) {
    case ACTOR_ACTION_NORMAL_BASE:
        CameraOrbitAngle = 0;
        CameraMode = CameraIdleModes[CameraActor->motion.action & 15];
        break;
    case ACTOR_ACTION_READY_BASE:
        if (CameraLastMode == CAMERA_STEALTH)
            CameraSnap = 1;
        CameraMode = CameraReadyModes[CameraActor->motion.action & 31];
        break;
    case ACTOR_ACTION_CROUCH_BASE:
        CameraMode = CAMERA_CROUCH;
        if (CameraActor->motion.action == ACTOR_ACTION_CROUCH_TURN) {
            CameraMode = CAMERA_HOLD;
            CameraHeldAction = CameraActor->motion.action;
            if (drawn)
                CameraHoldTicks = 3;
            else
                CameraHoldTicks = 0;
        }
        break;
    case ACTOR_ACTION_LEDGE_BASE:
        CameraMode = CAMERA_HANG;
        break;
    case ACTOR_ACTION_JUMP_BASE:
        if (action == ACTOR_ACTION_JUMP_BACKWARD)
            CameraMode = CAMERA_CLIMB;
        else
            CameraMode = CAMERA_NORMAL;
        if (CameraActor->motion.action == ACTOR_ACTION_JUMP_TURN) {
            CameraMode = CAMERA_HOLD;
            CameraHeldAction = CameraActor->motion.action;
            CameraHeldYaw = CameraActor->rotation->vy;
            CameraHoldTicks = 18;
        }
        break;
    case ACTOR_ACTION_TRANSITION_BASE:
        if (action == ACTOR_ACTION_FALL && CameraActor->motion.count < -9)
            CameraMode = CAMERA_FALL;
        else
            CameraMode = CAMERA_NORMAL;
        break;
    case ACTOR_ACTION_ATTACK_BASE:
        CameraMode = CAMERA_NORMAL;
        if (CameraActor->motion.action == ACTOR_ACTION_ATTACK_TURN_BACK) {
            CameraMode = CAMERA_HOLD;
            CameraHoldTicks = 3;
            CameraHeldAction = CameraActor->motion.action;
        }
        break;
    case ACTOR_ACTION_DEATH_BASE:
        GetTerrainHeight(CameraActor->position->vx, CameraActor->position->vy - 500,
            CameraActor->position->vz, TERRAIN_HEIGHT_UNCACHED);
        if (TerrainCurrentNode &&
            TerrainCurrentNode->x1 * 10 < CameraActor->position->vx - 2000 &&
            TerrainCurrentNode->x2 * 10 > CameraActor->position->vx + 2000 &&
            TerrainCurrentNode->z1 * 10 < CameraActor->position->vz - 2000 &&
            TerrainCurrentNode->z2 * 10 > CameraActor->position->vz + 2000)
            CameraDeathStyle = 1;
        else
            CameraDeathStyle = 0;
        CameraMode = CAMERA_DEATH;
        CameraReferenceView.rz = 0;
        CameraOrbitAngle = 0;
        CameraHoldTicks = 0;
        break;
    case ACTOR_ACTION_HURT_BASE:
        if (CameraActor->health < 1) {
            CameraMode = CAMERA_DEATH;
            CameraOrbitAngle = 0;
            CameraHoldTicks = 0;
            CameraDeathStyle = 0;
        } else if (action >= ACTOR_ACTION_HURT_LAUNCH_BACKWARD)
            CameraMode = CAMERA_DAMAGE;
        else
            CameraMode = CAMERA_NORMAL;
        break;
    case ACTOR_ACTION_WALL_BASE:
        RotateVectorS(&left, CameraActor->rotation->vx, CameraActor->rotation->vy, 0);
        RotateVectorS(&right, CameraActor->rotation->vx, CameraActor->rotation->vy, 0);
        front_left = GetTerrainHeight(CameraActor->position->vx + left.vx,
            CameraActor->position->vy - 500, CameraActor->position->vz + left.vz,
            TERRAIN_HEIGHT_UNCACHED);
        front_right = GetTerrainHeight(CameraActor->position->vx + right.vx,
            CameraActor->position->vy - 500, CameraActor->position->vz + right.vz,
            TERRAIN_HEIGHT_UNCACHED);
        back_left = GetTerrainHeight(CameraActor->position->vx - left.vx,
            CameraActor->position->vy - 500, CameraActor->position->vz - left.vz,
            TERRAIN_HEIGHT_UNCACHED);
        back_right = GetTerrainHeight(CameraActor->position->vx - right.vx,
            CameraActor->position->vy - 500, CameraActor->position->vz - right.vz,
            TERRAIN_HEIGHT_UNCACHED);
        if (front_left == TERRAIN_MISSING)
            selection |= 1;
        if (front_right == TERRAIN_MISSING)
            selection |= 2;
        if (back_right == TERRAIN_MISSING)
            selection |= 4;
        if (back_left == TERRAIN_MISSING)
            selection |= 8;
        if ((selection & 15) == 4)
            CameraMode = CAMERA_PEEK_RIGHT;
        else if ((selection & 15) == 8)
            CameraMode = CAMERA_PEEK_LEFT;
        else {
            if ((selection & 3) == 1)
                CameraMode = CAMERA_WALL_RIGHT;
            else if ((selection & 3) == 2)
                CameraMode = CAMERA_WALL_LEFT;
            else
                CameraMode = CAMERA_NORMAL;
        }
        break;
    case ACTOR_ACTION_ITEM_BASE:
    default:
        CameraMode = CAMERA_NORMAL;
        break;
    }
    SolveCameraPlacement(CameraActor->rotation, CameraPoses[CameraMode & 31][drawn].points,
        &difference);
    CameraSnap = 0;

apply:
    CameraReferenceView.vrx += difference.vrx;
    CameraReferenceView.vry += difference.vry;
    CameraReferenceView.vrz += difference.vrz;
    CameraReferenceView.vpx += difference.vpx;
    CameraReferenceView.vpy += difference.vpy;
    CameraReferenceView.vpz += difference.vpz;
    GsSetRefView2(&CameraReferenceView);
    CameraLastMode = CameraMode;
    eye_x = CameraReferenceView.vpx;
    eye_y = CameraReferenceView.vpy;
    GetTerrainHeight(eye_x, eye_y, CameraReferenceView.vpz,
        TERRAIN_HEIGHT_UNCACHED);
    if ((TerrainMaterial & TERRAIN_CLASS_MASK) == TERRAIN_SUBMERGED) {
        underwater = CameraActor->motion.action;
        if ((underwater & 0xff00) == ACTOR_ACTION_WATER_BASE) {
            if (underwater >= ACTOR_ACTION_UNDERWATER_IDLE ||
                underwater == ACTOR_ACTION_WATER_SURFACE ||
                underwater == ACTOR_ACTION_WATER_IDLE || underwater > ACTOR_ACTION_WATER_IDLE)
                underwater = 1;
            else
                underwater = 0;
        } else
            underwater = 0;
    } else
        underwater = 0;
    SetModelColorEffect(underwater);
}
