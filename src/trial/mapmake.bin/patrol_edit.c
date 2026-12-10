#include "trial_editor.h"
#include "trial_patrol.h"
#include "menu.h"
#include "audio.h"

/* The dispatcher supplies a cell, but patrol edits use the retained placement.
 * Commands preserve separate movement, facing, wait-count and stationary bits. */
void EditTrialPatrol(TrialMapCell *cell)
{
    TrialMapPlacement *placement = &TrialMapPlacements[TrialEditorPatrolPlacement];
    short column, row, dx, dz;
    short wait;
    short facing;

    if (TrialEditorRawPressedInput == MENU_BUTTON_CONFIRM) {
        if (placement->route_count == 1 &&
            ((placement->route[0] & TRIAL_PATROL_FACING_MASK) >> TRIAL_PATROL_FACING_SHIFT) != TrialEditorPatrolFacing)
            placement->route[0] = (placement->route[0] & ~TRIAL_PATROL_FACING_MASK) |
                ((TrialEditorPatrolFacing & TRIAL_PATROL_DIRECTION_MASK) << TRIAL_PATROL_FACING_SHIFT);
        /* World offsets narrow before either camera vector is changed. */
        dx = (placement->column - TrialEditorCursor[0]) * 1000;
        dz = (placement->row - TrialEditorCursor[1]) * 1000;
        TrialEditorEye.vx += dx;
        TrialEditorTarget.vx += dx;
        TrialEditorEye.vz -= dz;
        TrialEditorTarget.vz -= dz;
        TrialEditorCursor[0] = placement->column;
        TrialEditorCursor[1] = placement->row;
        UpdateTrialEditorView();
        TrialEditorMode = TRIAL_EDITOR_ACTORS;
        PlaySoundEffect(1, 127);
    } else if (TrialEditorRawPressedInput == MENU_BUTTON_CANCEL) {
        if (placement->route_count > 1) {
            placement->route_count--;
            TrialEditorPatrolFacing = GetTrialPatrolPosition(TrialEditorPatrolPlacement,
                placement->route_count, &column, &row);
            dx = (column - TrialEditorCursor[0]) * 1000;
            dz = (row - TrialEditorCursor[1]) * 1000;
            TrialEditorEye.vx += dx;
            TrialEditorTarget.vx += dx;
            TrialEditorEye.vz -= dz;
            TrialEditorTarget.vz -= dz;
            TrialEditorCursor[0] = column;
            TrialEditorCursor[1] = row;
            UpdateTrialEditorView();
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
        }
    } else if (TrialEditorRawPressedInput == MENU_BUTTON_SQUARE) {
        /* Count zero intentionally reads the byte before the route array. */
        wait = (placement->route[placement->route_count - 1] & TRIAL_PATROL_WAIT_MASK) >> TRIAL_PATROL_WAIT_SHIFT;
        if (placement->route[placement->route_count - 1] >> TRIAL_PATROL_STATIONARY_SHIFT) {
            if (wait == 1) {
                placement->route_count--;
                PlaySoundEffect(MENU_SOUND_EDIT, 127);
            } else if (wait != 0) {
                placement->route[placement->route_count - 1] = (placement->route[placement->route_count - 1] & ~TRIAL_PATROL_WAIT_MASK) |
                    (((wait - 1) & TRIAL_PATROL_WAIT_MAX) << TRIAL_PATROL_WAIT_SHIFT);
                PlaySoundEffect(MENU_SOUND_EDIT, 127);
            }
        }
    } else if (TrialEditorRawPressedInput == MENU_BUTTON_TRIANGLE) {
        wait = (placement->route[placement->route_count - 1] & TRIAL_PATROL_WAIT_MASK) >> TRIAL_PATROL_WAIT_SHIFT;
        facing = (placement->route[placement->route_count - 1] & TRIAL_PATROL_FACING_MASK) >> TRIAL_PATROL_FACING_SHIFT;
        if (!(placement->route[placement->route_count - 1] >> TRIAL_PATROL_STATIONARY_SHIFT) || facing != TrialEditorPatrolFacing ||
            placement->route_count == 1) {
            if (placement->route_count < TRIAL_MAP_ROUTE_CAPACITY) {
                placement->route[placement->route_count] &= ~TRIAL_PATROL_DIRECTION_MASK;
                placement->route[placement->route_count] =
                    (placement->route[placement->route_count] & ~TRIAL_PATROL_FACING_MASK) |
                    ((TrialEditorPatrolFacing & TRIAL_PATROL_DIRECTION_MASK) << TRIAL_PATROL_FACING_SHIFT);
                placement->route[placement->route_count] =
                    (placement->route[placement->route_count] & ~TRIAL_PATROL_WAIT_MASK) | (1 << TRIAL_PATROL_WAIT_SHIFT);
                placement->route[placement->route_count] |= TRIAL_PATROL_STATIONARY_MASK;
                placement->route_count++;
                PlaySoundEffect(MENU_SOUND_EDIT, 127);
            } else
                PlaySoundEffect(MENU_SOUND_REJECT, 127);
        } else if (wait != TRIAL_PATROL_WAIT_MAX) {
            placement->route[placement->route_count - 1] = (placement->route[placement->route_count - 1] & ~TRIAL_PATROL_WAIT_MASK) |
                (((wait + 1) & TRIAL_PATROL_WAIT_MAX) << TRIAL_PATROL_WAIT_SHIFT);
            PlaySoundEffect(MENU_SOUND_EDIT, 127);
        }
    } else if (placement->route_count < TRIAL_MAP_ROUTE_CAPACITY) {
        /* Turn first; only a repeated facing attempts a terrain-checked step. */
        if (TrialEditorPressedInput == PAD_UP && TrialEditorCursor[1] != 0) {
            if (TrialEditorPatrolFacing != 0) {
                TrialEditorPatrolFacing = 0;
                TrialEditorSkipCursor = 1;
            } else if (CanTrialPatrolStep(0, TrialEditorCursor[0], TrialEditorCursor[1])) {
                placement->route[placement->route_count] &= ~TRIAL_PATROL_DIRECTION_MASK;
                goto move;
            } else
                TrialEditorSkipCursor = 1;
        } else if (TrialEditorPressedInput == PAD_DOWN && TrialEditorCursor[1] != TRIAL_MAP_ROWS - 1) {
            if (TrialEditorPatrolFacing != 2) {
                TrialEditorPatrolFacing = 2;
                TrialEditorSkipCursor = 1;
            } else if (CanTrialPatrolStep(2, TrialEditorCursor[0], TrialEditorCursor[1])) {
                placement->route[placement->route_count] =
                    (placement->route[placement->route_count] & ~TRIAL_PATROL_DIRECTION_MASK) | 2;
                goto move;
            } else
                TrialEditorSkipCursor = 1;
        } else if (TrialEditorPressedInput == PAD_RIGHT && TrialEditorCursor[0] != TRIAL_MAP_COLUMNS - 1) {
            if (TrialEditorPatrolFacing != 1) {
                TrialEditorPatrolFacing = 1;
                TrialEditorSkipCursor = 1;
            } else if (CanTrialPatrolStep(1, TrialEditorCursor[0], TrialEditorCursor[1])) {
                placement->route[placement->route_count] =
                    (placement->route[placement->route_count] & ~TRIAL_PATROL_DIRECTION_MASK) | 1;
                goto move;
            } else
                TrialEditorSkipCursor = 1;
        } else if (TrialEditorPressedInput == PAD_LEFT && TrialEditorCursor[0] != 0) {
            if (TrialEditorPatrolFacing != 3) {
                TrialEditorPatrolFacing = 3;
                TrialEditorSkipCursor = 1;
            } else if (CanTrialPatrolStep(3, TrialEditorCursor[0], TrialEditorCursor[1])) {
                placement->route[placement->route_count] |= 3;
move:
                /* The cursor moves later in the shared tool dispatcher. */
                placement->route[placement->route_count] &= ~TRIAL_PATROL_FACING_MASK;
                placement->route[placement->route_count] &= ~TRIAL_PATROL_WAIT_MASK;
                placement->route[placement->route_count] &= ~TRIAL_PATROL_STATIONARY_MASK;
                placement->route_count++;
                PlaySoundEffect(MENU_SOUND_EDIT, 127);
            } else
                TrialEditorSkipCursor = 1;
        }
    } else if (TrialEditorPressedInput & PAD_DIRECTIONS) {
        PlaySoundEffect(MENU_SOUND_REJECT, 127);
        TrialEditorSkipCursor = 1;
    }
}
