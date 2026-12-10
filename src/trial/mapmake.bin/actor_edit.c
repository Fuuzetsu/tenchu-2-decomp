#include "trial_editor.h"
#include "menu.h"
#include "trial_patrol.h"
#include "audio.h"

/* Place, delete or turn an actor, or enter patrol editing at its route end. */
void EditTrialActors(TrialMapCell *cell)
{
    TrialMapPlacement *placement;
    short index;
    unsigned char kind;
    short category;
    short column, row, dx, dz;
    TrialPatrolCommand command;

    if (TrialEditorRawPressedInput == MENU_BUTTON_CONFIRM) {
        if (cell->placement != TRIAL_MAP_NO_PLACEMENT) {
            PlaySoundEffect(MENU_SOUND_REJECT, 127);
        } else if ((cell->action & TRIAL_TERRAIN_PLACEMENT_SURFACES) && (cell->heights >> 8) != 6 &&
                   (cell->action & TRIAL_TERRAIN_TRAP_MASK) != TRIAL_TERRAIN_TRAP_SWITCH &&
                   cell->object == TRIAL_MAP_NO_OBJECT) {
            kind = TrialEditorActorChoices[TrialEditorActorChoiceIndex].kind & 0xf0;
            if ((kind == 0 || kind == 0x10) && (cell->action & TRIAL_TERRAIN_UNDERGROUND)) {
                PlaySoundEffect(MENU_SOUND_REJECT, 127);
            } else {
                kind = TrialEditorActorChoices[TrialEditorActorChoiceIndex].kind & 0xf0;
                if (kind == 0 || kind == 0x10 || kind == 0xf0 || kind == 0xe0 ||
                    kind == 0x90) {
                    index = FindTrialPlacementKind(
                        TrialEditorActorChoices[TrialEditorActorChoiceIndex].kind);
                    if (index >= 0) {
                        placement = &TrialMapPlacements[index];
                        cell->placement = index;
                        /* This also clears cell->placement when both cells alias. */
                        TrialMapLayout[placement->row][placement->column].placement = TRIAL_MAP_NO_PLACEMENT;
                        placement->route_count = 1;
                        placement->column = TrialEditorCursor[0];
                        placement->row = TrialEditorCursor[1];
                        placement->route[0] =
                            PackTrialPatrolCommand(0, 2, 0) | TRIAL_PATROL_STATIONARY;
                        PlaySoundEffect(MENU_SOUND_EDIT, 127);
                        goto repeat;
                    }
                }
                if (TrialPlacementCount < TRIAL_MAP_PLACEMENT_COUNT) {
                    index = FindFreeTrialPlacement();
                    /* An inconsistent full pool returns before repeat bookkeeping. */
                    if (index == -1)
                        return;
                    placement = &TrialMapPlacements[index];
                    cell->placement = index;
                    placement->kind =
                        TrialEditorActorChoices[TrialEditorActorChoiceIndex].kind;
                    placement->route_count = 1;
                    placement->column = TrialEditorCursor[0];
                    placement->row = TrialEditorCursor[1];
                    placement->route[0] =
                        PackTrialPatrolCommand(0, 2, 0) | TRIAL_PATROL_STATIONARY;
                    TrialPlacementCount++;
                    PlaySoundEffect(MENU_SOUND_EDIT, 127);
                } else {
                    PlaySoundEffect(MENU_SOUND_REJECT, 127);
                }
            }
        } else {
            PlaySoundEffect(MENU_SOUND_REJECT, 127);
        }
    } else if (TrialEditorRawPressedInput == MENU_BUTTON_CANCEL) {
        unsigned char placed_kind;

        /* The placement lookup precedes the empty-cell check, even for 255. */
        placed_kind = TrialEditorMissionData.placements[cell->placement].kind;
        /* Reuse the short placement index for the deletion decision. */
        index = 0;
        if (cell->placement != TRIAL_MAP_NO_PLACEMENT && (category = placed_kind & 0xf0) != 0 &&
            category != 0x10 && category != 0x90) {
            switch (TrialEditorMissionData.header.flags & TRIAL_MISSION_OBJECTIVE_MASK) {
            case TRIAL_OBJECTIVE_REACH:
                if (placed_kind == TRIAL_PLACEMENT_SHIUNSAI)
                    break;
                index = 1;
                break;
            case TRIAL_OBJECTIVE_ASSASSINATE:
                if (category == 0xf0 || category == 0xe0)
                    break;
                index = 1;
                break;
            case TRIAL_OBJECTIVE_ELIMINATE_ALL:
                if (category == 0xf0 || category == 0xe0)
                    break;
                index = 1;
                break;
            default:
                index = 1;
                break;
            }
            if (index) {
                TrialEditorMissionData.placements[cell->placement].kind = TRIAL_PLACEMENT_UNUSED;
                cell->placement = TRIAL_MAP_NO_PLACEMENT;
                TrialPlacementCount--;
                PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            }
        }
    } else if (TrialEditorRawPressedInput == MENU_BUTTON_TRIANGLE) {
        if (cell->placement != TRIAL_MAP_NO_PLACEMENT) {
            placement = &TrialMapPlacements[cell->placement];
            /* Turning starts a fresh stationary command, clearing movement/wait. */
            command.bits.direction = 0;
            command.bits.facing = ((placement->route[0] & TRIAL_PATROL_FACING_MASK) >> TRIAL_PATROL_FACING_SHIFT) + 1;
            command.bits.wait = 0;
            command.bits.stationary = 1;
            placement->route[0] = command.packed;
            PlaySoundEffect(MENU_SOUND_EDIT, 127);
        }
    } else if (TrialEditorRawPressedInput == MENU_BUTTON_SQUARE) {
        if (cell->placement != TRIAL_MAP_NO_PLACEMENT) {
            placement = &TrialMapPlacements[cell->placement];
            command.bits.direction = 0;
            command.bits.facing = ((placement->route[0] & TRIAL_PATROL_FACING_MASK) >> TRIAL_PATROL_FACING_SHIFT) - 1;
            command.bits.wait = 0;
            command.bits.stationary = 1;
            placement->route[0] = command.packed;
            PlaySoundEffect(MENU_SOUND_EDIT, 127);
        }
    } else if (TrialEditorRawPressedInput == MENU_BUTTON_R1) {
        if (cell->placement != TRIAL_MAP_NO_PLACEMENT && cell->placement != 0 &&
            !(cell->action & TRIAL_TERRAIN_UNDERGROUND)) {
            kind = TrialEditorMissionData.placements[cell->placement].kind;
            if (kind != TRIAL_PLACEMENT_KIKU && kind != TRIAL_PLACEMENT_SEKIYA &&
                kind != TRIAL_PLACEMENT_DOCUMENT && kind != TRIAL_PLACEMENT_SECRET_SCROLL_1 &&
                kind != TRIAL_PLACEMENT_SECRET_SCROLL_2 && kind != TRIAL_PLACEMENT_SECRET_SCROLL_3) {
                placement = &TrialEditorMissionData.placements[(short)cell->placement];
                TrialEditorPatrolPlacement = cell->placement;
                TrialEditorPatrolFacing = GetTrialPatrolPosition(
                    cell->placement, placement->route_count, &column, &row);
                /* These translations narrow before addition to the full vectors. */
                dx = (column - TrialEditorCursor[0]) * 1000;
                dz = (row - TrialEditorCursor[1]) * 1000;
                TrialEditorEye.vx += dx;
                TrialEditorTarget.vx += dx;
                TrialEditorEye.vz -= dz;
                TrialEditorTarget.vz -= dz;
                TrialEditorCursor[0] = column;
                TrialEditorCursor[1] = row;
                UpdateTrialEditorView();
                TrialEditorPatrolPreviewStep = 0;
                TrialEditorPatrolPreviewDirection = 1;
                TrialEditorMode = TRIAL_EDITOR_PATROLS;
                PlaySoundEffect(0, 127);
            }
        }
    } else if (TrialEditorRawPressedInput == MENU_BUTTON_L2 ||
               ((TrialEditorHeldInput & TRIAL_EDITOR_PALETTE_BUTTONS) == MENU_BUTTON_L2 &&
                TrialEditorChoiceRepeatTicks >= TRIAL_EDITOR_REPEAT_TICKS && !(GameTick & 1))) {
        TrialEditorActorChoiceIndex--;
        if (TrialEditorActorChoiceIndex < 0)
            TrialEditorActorChoiceIndex = TrialEditorActorChoiceCount - 1;
        if (TrialEditorActorChoiceColumn > 0)
            TrialEditorActorChoiceColumn--;
        PlaySoundEffect(MENU_SOUND_CURSOR, 127);
    } else if (TrialEditorRawPressedInput == MENU_BUTTON_R2 ||
               ((TrialEditorHeldInput & TRIAL_EDITOR_PALETTE_BUTTONS) == MENU_BUTTON_R2 &&
                TrialEditorChoiceRepeatTicks >= TRIAL_EDITOR_REPEAT_TICKS && !(GameTick & 1))) {
        if (TrialEditorActorChoices[TrialEditorActorChoiceIndex + 1].kind == TRIAL_PLACEMENT_UNUSED)
            TrialEditorActorChoiceIndex = 0;
        else
            TrialEditorActorChoiceIndex++;
        if (TrialEditorActorChoiceColumn < TRIAL_EDITOR_PALETTE_COLUMNS - 1)
            TrialEditorActorChoiceColumn++;
        PlaySoundEffect(MENU_SOUND_CURSOR, 127);
    }
repeat:
    if ((TrialEditorHeldInput & TRIAL_EDITOR_PALETTE_BUTTONS) == MENU_BUTTON_L2 ||
        (TrialEditorHeldInput & TRIAL_EDITOR_PALETTE_BUTTONS) == MENU_BUTTON_R2)
        TrialEditorChoiceRepeatTicks++;
    else
        TrialEditorChoiceRepeatTicks = 0;
}
