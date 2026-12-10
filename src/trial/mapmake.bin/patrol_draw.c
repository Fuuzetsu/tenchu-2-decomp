#include "trial_editor.h"
#include "trial_patrol.h"
#include "model_draw.h"
#include "sdk_sprite.h"
#include "screen_effect.h"
#include "hud.h"

/* The seven wait counts select one-based icon models. */
static inline ModelInstance **PatrolWaitModelSlot(int wait, ModelInstance **models)
{
    wait--;
    return &models[wait];
}

void DrawTrialEditorPatrol(short editing)
{
    short points[2][2]; /* Current and preceding projected positions. */
    TrialMapPlacement *placement;
    TrialMapCell *cell;
    ModelInstance **icon;
    int column, row, height, step, depth, previous_depth;
    int facing;
    short stationary, wait, stacked = 0;
    unsigned char direction;
    short move_direction;

    if (!editing) {
        cell = &TrialMapLayout[TrialEditorCursor[1]][TrialEditorCursor[0]];
        placement = &TrialMapPlacements[cell->placement];
    } else
        placement = &TrialMapPlacements[TrialEditorPatrolPlacement];
    column = placement->column;
    row = placement->row;
    cell = &TrialMapLayout[row][column];
    if (cell->action & TRIAL_TERRAIN_UNDERGROUND)
        height = (cell->heights & 255) * TRIAL_EDITOR_HEIGHT_STEP;
    else
        height = -((cell->heights >> 8) * TRIAL_EDITOR_HEIGHT_STEP);
    TrialEditorPatrolMarkerModel->parts[0].coord.coord.t[0] =
        (column * TRIAL_MAP_CELL_SIZE - TRIAL_MAP_CENTER_OFFSET_X) >> TRIAL_EDITOR_WORLD_SCALE_SHIFT;
    TrialEditorPatrolMarkerModel->parts[0].coord.coord.t[2] =
        (TRIAL_MAP_CENTER_OFFSET_Z - row * TRIAL_MAP_CELL_SIZE) >> TRIAL_EDITOR_WORLD_SCALE_SHIFT;
    TrialEditorPatrolMarkerModel->parts[0].coord.coord.t[1] = height - 80;
    TrialEditorPatrolMarkerModel->parts[0].rotation.vy =
        (placement->route[0] & TRIAL_PATROL_FACING_MASK) << 8;
    TrialEditorPatrolMarkerModel->root.coord.flg = 0;
    UpdateModelPart(&TrialEditorPatrolMarkerModel->parts[0]);
    ScaleMatrix(&TrialEditorPatrolMarkerModel->parts[0].coord.coord,
                &TrialEditorPlacementScale);
    depth = ProjectModelPoint(&TrialEditorPatrolMarkerModel->parts[0].coord,
                              (long *)points[0]);
    ModelDrawMode = MODEL_DRAW_FADED;
    if (!editing)
        DrawModelInstance(TrialEditorPatrolMarkerModel);
    for (step = 0; step < placement->route_count; step++) {
        stationary = placement->route[step] >> TRIAL_PATROL_STATIONARY_SHIFT;
        facing = (placement->route[step] & TRIAL_PATROL_FACING_MASK) >> TRIAL_PATROL_FACING_SHIFT;
        wait = (placement->route[step] & TRIAL_PATROL_WAIT_MASK) >> TRIAL_PATROL_WAIT_SHIFT;
        direction = placement->route[step] & TRIAL_PATROL_DIRECTION_MASK;
        move_direction = direction;
        if (!stationary) {
            if (move_direction == 0)
                row--;
            else if (move_direction == 1)
                column++;
            else if (move_direction == 2)
                row++;
            else if (move_direction == 3)
                column--;
            stacked = 0;
        } else if (editing)
            stacked++;
        if (!stationary)
            facing = move_direction;
        if (!editing && step == TrialEditorPatrolPreviewStep)
            DrawTrialPlacementDot(0, column - 150, row - 98);
        cell = &TrialMapLayout[row][column];
        if (cell->action & TRIAL_TERRAIN_UNDERGROUND)
            height = (cell->heights & 255) * TRIAL_EDITOR_HEIGHT_STEP;
        else
            height = -((cell->heights >> 8) * TRIAL_EDITOR_HEIGHT_STEP);
        TrialEditorPatrolMarkerModel->parts[0].coord.coord.t[0] =
            (column * TRIAL_MAP_CELL_SIZE - TRIAL_MAP_CENTER_OFFSET_X) >> TRIAL_EDITOR_WORLD_SCALE_SHIFT;
        TrialEditorPatrolMarkerModel->parts[0].coord.coord.t[2] =
            (TRIAL_MAP_CENTER_OFFSET_Z - row * TRIAL_MAP_CELL_SIZE) >> TRIAL_EDITOR_WORLD_SCALE_SHIFT;
        TrialEditorPatrolMarkerModel->parts[0].coord.coord.t[1] = height - 80;
        if (step == placement->route_count - 1) {
            if (editing)
                facing = (unsigned short)TrialEditorPatrolFacing;
        } else if (step != 0 && TrialEditorPatrolPreviewDirection <= 0)
            facing = (facing + 2) & TRIAL_PATROL_DIRECTION_MASK;
        TrialEditorPatrolMarkerModel->parts[0].rotation.vy = facing << 10;
        TrialEditorPatrolMarkerModel->root.coord.flg = 0;
        UpdateModelPart(&TrialEditorPatrolMarkerModel->parts[0]);
        ScaleMatrix(&TrialEditorPatrolMarkerModel->parts[0].coord.coord,
                    &TrialEditorPlacementScale);
        points[1][0] = points[0][0];
        points[1][1] = points[0][1];
        previous_depth = depth;
        depth = ProjectModelPoint(&TrialEditorPatrolMarkerModel->parts[0].coord,
                                  (long *)points[0]);
        if (column >= TrialEditorVisibleOrigin[0] &&
            column < TrialEditorVisibleOrigin[0] + TRIAL_EDITOR_VIEW_SIZE &&
            row >= TrialEditorVisibleOrigin[1] &&
            row < TrialEditorVisibleOrigin[1] + TRIAL_EDITOR_VIEW_SIZE) {
            if (editing == 1 || (!editing && step == TrialEditorPatrolPreviewStep)) {
                if (editing == 1 || !stationary)
                    DrawModelInstance(TrialEditorPatrolMarkerModel);
                if ((facing = wait)) {
                    int icon_direction;
                    int icon_lift;
                    int offset_x;
                    int offset_z;
                    icon_direction = (placement->route[step] & TRIAL_PATROL_FACING_MASK) >> TRIAL_PATROL_FACING_SHIFT;
                    icon = PatrolWaitModelSlot(facing, TrialEditorRouteModels);
                    offset_x = TrialEditorRouteIconOffsets[icon_direction][0] - TRIAL_MAP_CENTER_OFFSET_X;
                    (*icon)->parts[0].coord.coord.t[0] =
                        (column * TRIAL_MAP_CELL_SIZE + offset_x) >> TRIAL_EDITOR_WORLD_SCALE_SHIFT;
                    offset_z = TrialEditorRouteIconOffsets[icon_direction][1] + TRIAL_MAP_CENTER_OFFSET_Z;
                    (*icon)->parts[0].coord.coord.t[2] =
                        (offset_z - row * TRIAL_MAP_CELL_SIZE) >> TRIAL_EDITOR_WORLD_SCALE_SHIFT;
                    icon_lift = stacked * 40 + 160;
                    (*icon)->parts[0].coord.coord.t[1] = height - icon_lift;
                    (*icon)->parts[0].rotation.vy = icon_direction << 10;
                    (*icon)->root.coord.flg = 0;
                    UpdateModelPart(&(*icon)->parts[0]);
                    ScaleMatrix(&(*icon)->parts[0].coord.coord, &TrialEditorPlacementScale);
                    DrawModelInstance(*icon);
                }
            }
            if (depth >= 0 && previous_depth >= 0)
                DrawTrialPatrolLine(points[0][0], points[0][1], points[1][0], points[1][1],
                    previous_depth < depth ? previous_depth + 4 : depth + 4);
        }
    }
    if (!editing) {
        if (GameTick % 10 == 0 && placement->route_count >= 2) {
            TrialEditorPatrolPreviewStep += TrialEditorPatrolPreviewDirection;
            if (TrialEditorPatrolPreviewStep > placement->route_count - 1) {
                TrialEditorPatrolPreviewStep = placement->route_count - 1;
                if (column == placement->column && row == placement->row) {
                    TrialEditorPatrolPreviewDirection = 1;
                    TrialEditorPatrolPreviewStep = 0;
                } else
                    TrialEditorPatrolPreviewDirection = -1;
            } else if (TrialEditorPatrolPreviewStep < 0) {
                TrialEditorPatrolPreviewDirection = 1;
                TrialEditorPatrolPreviewStep++;
            }
        }
    }
    if (editing == 1)
        DrawHudNumber(TRIAL_MAP_ROUTE_CAPACITY - placement->route_count, -115, 95, 0);
}
