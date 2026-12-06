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
    int layer, x, z, next_x, next_z, temporary;
    short scale, base_x, base_z;
    unsigned int color;

    if (ItemResetPending) {
        PlaceMissionItemUnlocks();
        ItemResetPending = 0;
    }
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

    layer = 0;
    while (PlayerActor->position->vy / 10 <= MapExplorationLayers[CurrentMap][layer].y)
        layer++;
    base_x = MapExplorationLayers[CurrentMap][layer].origin & 255;
    x = (base_x + (((PlayerActor->position->vx / 10 - MapExplorationLayers[CurrentMap][layer].x) *
                    MapExplorationScales[CurrentMap]) >> 16)) >> MISSION_MAP_TILE_SHIFT;
    base_z = MapExplorationLayers[CurrentMap][layer].origin >> 8;
    z = (base_z - (((PlayerActor->position->vz / 10 - MapExplorationLayers[CurrentMap][layer].z) *
                    MapExplorationScales[CurrentMap]) >> 16)) >> MISSION_MAP_TILE_SHIFT;
    if (x < 0)
        x = 0;
    else if (x > MISSION_MAP_COLUMNS - 1)
        x = MISSION_MAP_COLUMNS - 1;
    if (z < 0)
        z = 0;
    else if (z > MISSION_MAP_ROWS - 1)
        z = MISSION_MAP_ROWS - 1;
    MapExplorationBits[z * MISSION_MAP_ROW_BYTES + x / 8] |= 1 << (x & 7);
    GetMoveVector(&position, 4, 0, PlayerActor->rotation->vy);
    position.vx += PlayerActor->position->vx;
    position.vz += PlayerActor->position->vz;
    next_x = (base_x + (((position.vx / 10 - MapExplorationLayers[CurrentMap][layer].x) *
                         MapExplorationScales[CurrentMap]) >> 16)) >> MISSION_MAP_TILE_SHIFT;
    next_z = (base_z - (((position.vz / 10 - MapExplorationLayers[CurrentMap][layer].z) *
                         MapExplorationScales[CurrentMap]) >> 16)) >> MISSION_MAP_TILE_SHIFT;
    if (next_x < 0)
        next_x = 0;
    else if (next_x > MISSION_MAP_COLUMNS - 1)
        next_x = MISSION_MAP_COLUMNS - 1;
    if (next_z < 0)
        next_z = 0;
    else if (next_z > MISSION_MAP_ROWS - 1)
        next_z = MISSION_MAP_ROWS - 1;
    if (next_x < x) {
        temporary = x;
        x = next_x;
        next_x = temporary;
    }
    if (next_z < z) {
        temporary = z;
        z = next_z;
        next_z = temporary;
    }
    for (; z <= next_z; z++)
        for (temporary = x; temporary <= next_x; temporary++)
            MapExplorationBits[z * MISSION_MAP_ROW_BYTES + temporary / 8] |= 1 << (temporary & 7);
}
