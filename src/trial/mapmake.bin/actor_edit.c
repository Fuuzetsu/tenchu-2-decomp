#include "trial_editor.h"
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

    if (TrialEditorRawPressedInput == 0x2000) {
        if (cell->placement != 255) {
            PlaySoundEffect(6, 127);
        } else if ((cell->action & 0x431) && (cell->heights >> 8) != 6 &&
                   (cell->action & TRIAL_TERRAIN_TRAP_MASK) != TRIAL_TERRAIN_TRAP_SWITCH &&
                   cell->object == 63) {
            kind = TrialEditorActorChoices[TrialEditorActorChoiceIndex].kind & 0xf0;
            if ((kind == 0 || kind == 0x10) && (cell->action & 0x400)) {
                PlaySoundEffect(6, 127);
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
                        TrialMapLayout[placement->row][placement->column].placement = 255;
                        placement->route_count = 1;
                        placement->column = TrialEditorCursor[0];
                        placement->row = TrialEditorCursor[1];
                        placement->route[0] =
                            PackTrialPatrolCommand(0, 2, 0) | TRIAL_PATROL_STATIONARY;
                        PlaySoundEffect(7, 127);
                        goto repeat;
                    }
                }
                if (TrialPlacementCount < 20) {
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
                    PlaySoundEffect(7, 127);
                } else {
                    PlaySoundEffect(6, 127);
                }
            }
        } else {
            PlaySoundEffect(6, 127);
        }
    } else if (TrialEditorRawPressedInput == 0x4000) {
        unsigned char placed_kind;

        /* The placement lookup precedes the empty-cell check, even for 255. */
        placed_kind = TrialEditorMissionData.placements[cell->placement].kind;
        /* Reuse the short placement index for the deletion decision. */
        index = 0;
        if (cell->placement != 255 && (category = placed_kind & 0xf0) != 0 &&
            category != 0x10 && category != 0x90) {
            switch (TrialEditorMissionData.header.flags & TRIAL_MISSION_OBJECTIVE_MASK) {
            case TRIAL_OBJECTIVE_REACH:
                if (placed_kind == 0xed)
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
                TrialEditorMissionData.placements[cell->placement].kind = 255;
                cell->placement = 255;
                TrialPlacementCount--;
                PlaySoundEffect(3, 127);
            }
        }
    } else if (TrialEditorRawPressedInput == 0x1000) {
        if (cell->placement != 255) {
            placement = &TrialMapPlacements[cell->placement];
            /* Turning starts a fresh stationary command, clearing movement/wait. */
            command.bits.direction = 0;
            command.bits.facing = ((placement->route[0] & 12) >> 2) + 1;
            command.bits.wait = 0;
            command.bits.stationary = 1;
            placement->route[0] = command.packed;
            PlaySoundEffect(7, 127);
        }
    } else if (TrialEditorRawPressedInput == 0x8000) {
        if (cell->placement != 255) {
            placement = &TrialMapPlacements[cell->placement];
            command.bits.direction = 0;
            command.bits.facing = ((placement->route[0] & 12) >> 2) - 1;
            command.bits.wait = 0;
            command.bits.stationary = 1;
            placement->route[0] = command.packed;
            PlaySoundEffect(7, 127);
        }
    } else if (TrialEditorRawPressedInput == 0x800) {
        if (cell->placement != 255 && cell->placement != 0 && !(cell->action & 0x400)) {
            kind = TrialEditorMissionData.placements[cell->placement].kind;
            if (kind != 0x11 && kind != 0x13 && kind != 0x90 && kind != 0x91 &&
                kind != 0x92 && kind != 0x93) {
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
    } else if (TrialEditorRawPressedInput == 0x100 ||
               ((TrialEditorHeldInput & 0x300) == 0x100 &&
                TrialEditorChoiceRepeatTicks >= 11 && !(GameTick & 1))) {
        TrialEditorActorChoiceIndex--;
        if (TrialEditorActorChoiceIndex < 0)
            TrialEditorActorChoiceIndex = TrialEditorActorChoiceCount - 1;
        if (TrialEditorActorChoiceColumn > 0)
            TrialEditorActorChoiceColumn--;
        PlaySoundEffect(4, 127);
    } else if (TrialEditorRawPressedInput == 0x200 ||
               ((TrialEditorHeldInput & 0x300) == 0x200 &&
                TrialEditorChoiceRepeatTicks >= 11 && !(GameTick & 1))) {
        if (TrialEditorActorChoices[TrialEditorActorChoiceIndex + 1].kind == 255)
            TrialEditorActorChoiceIndex = 0;
        else
            TrialEditorActorChoiceIndex++;
        if (TrialEditorActorChoiceColumn < 4)
            TrialEditorActorChoiceColumn++;
        PlaySoundEffect(4, 127);
    }
repeat:
    if ((TrialEditorHeldInput & 0x300) == 0x100 ||
        (TrialEditorHeldInput & 0x300) == 0x200)
        TrialEditorChoiceRepeatTicks++;
    else
        TrialEditorChoiceRepeatTicks = 0;
}
