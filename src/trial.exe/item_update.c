#include "camera.h"
#include "effect.h"
#include "item.h"
#include "model_draw.h"

void UpdateItems(void)
{
    ItemSlot *slot = &ItemList;
    VECTOR position, difference, attachment, fallback;
    VECTOR *hit, *origin;
    SVECTOR direction;
    int temporary;
    short scale;
    unsigned int color;

    if (HeldItemModel) {
        HeldItemModel->root.coord.coord = IdentityMatrix;
        HeldItemModel->root.coord.flg = 0;
        HeldItemModel->root.coord.super = &PlayerActor->model->parts[11].coord;
        UpdateModelPartZYX(&HeldItemModel->parts[0]);
        ModelDrawMode = MODEL_DRAW_FADED;
        DrawModelInstance(HeldItemModel);
    }
    while (slot = slot->next)
        ItemHandlers[slot->handler](slot);

    if (CameraMode == CAMERA_ITEM_AIM) {
        ItemAimTicks++;
        setVector(&direction, CameraReferenceView.vrx - CameraReferenceView.vpx,
                  CameraReferenceView.vry - CameraReferenceView.vpy,
                  CameraReferenceView.vrz - CameraReferenceView.vpz);
        VectorNormalSS(&direction, &direction);
        setVector(&position, CameraReferenceView.vpx,
                  CameraReferenceView.vpy, CameraReferenceView.vpz);
        hit = TraceItemAim(&position, &direction, -1);
        origin = GetModelWorldPoint(&PlayerActor->model->parts[0].coord, 0);
        attachment = *origin;
        if (!hit) {
            hit = &fallback;
            setVector(hit, CameraReferenceView.vpx + direction.vx * 4,
                      CameraReferenceView.vpy + direction.vy * 4,
                      CameraReferenceView.vpz + direction.vz * 4);
        }
        setVector(&difference, hit->vx - origin->vx,
                  hit->vy - origin->vy, hit->vz - origin->vz);
        if (difference.vx * direction.vx + difference.vy * direction.vy +
            difference.vz * direction.vz > 0) {
            ItemAimPosition = *hit;
            ItemAimPosition.vx += direction.vx >> 3;
            ItemAimPosition.vy += direction.vy >> 3;
            ItemAimPosition.vz += direction.vz >> 3;
            setVector(&ItemAim, difference.vx, difference.vy, difference.vz);
            Square0(&ItemAim, &difference);
            temporary = difference.vx + difference.vz;
            ItemAim.pad = SquareRoot0(temporary);
            ItemAimPosition.pad = SquareRoot0(temporary + difference.vy);
            if (ItemAimPosition.pad > 12288)
                scale = 2048;
            else if (ItemAimPosition.pad > 4096)
                scale = 4096 - ((ItemAimPosition.pad - 4096) >> 2);
            else
                scale = 4096;
        } else {
            setVector(&ItemAim, direction.vx, direction.vy, direction.vz);
            Square0(&ItemAim, &difference);
            ItemAimPosition.pad = SquareRoot0(difference.vx + difference.vy + difference.vz);
            setVector(&ItemAimPosition, origin->vx + direction.vx * 4,
                      origin->vy + direction.vy * 4, origin->vz + direction.vz * 4);
            scale = 2048;
            ItemAim.pad = -1;
        }
        if (PlayerActor->selected != ITEM_GRAPPLE) {
            color = 0xffffff;
            ScreenOverlaySprite.rotate += 0x4000;
        } else {
            hit = TraceGrappleAim(&position, &attachment, &direction, -1);
            if (hit) {
                setVector(&difference, hit->vx - origin->vx,
                          hit->vy - origin->vy, hit->vz - origin->vz);
                if (difference.vx * direction.vx + difference.vy * direction.vy +
                    difference.vz * direction.vz <= 0)
                    hit = 0;
            }
            if (hit) {
                ItemAimPosition = *hit;
                setVector(&ItemAim, hit->vx - origin->vx,
                          hit->vy - origin->vy, hit->vz - origin->vz);
                Square0(&ItemAim, &difference);
                temporary = difference.vx + difference.vz;
                ItemAim.pad = SquareRoot0(temporary);
                ItemAimPosition.pad = SquareRoot0(temporary + difference.vy);
                color = 0xffffff;
                ScreenOverlaySprite.rotate += 0x4000;
            } else {
                color = 0x404040;
                ItemAim.pad = -1;
            }
        }
        DrawScreenOverlay(scale, color);
    } else if (CameraMode == CAMERA_LOOK) {
        ItemAim.pad = -1;
        setVector(&ItemAim, CameraReferenceView.vrx - CameraReferenceView.vpx,
                  CameraReferenceView.vry - CameraReferenceView.vpy,
                  CameraReferenceView.vrz - CameraReferenceView.vpz);
    } else
        ItemAimTicks = 0;

}
