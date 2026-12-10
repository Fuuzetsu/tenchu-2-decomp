#include "trial_editor.h"
#include "menu.h"
#include "audio.h"
#include "graphics.h"

void EditTrialTerrain(TrialMapCell *cell)
{
    if (TrialEditorRawInput & MENU_BUTTON_R1) {
        if (TrialEditorRawPressedInput == MENU_BUTTON_TRIANGLE) {
            if (cell->object == TRIAL_MAP_NO_OBJECT) {
                cell->terrain_rotation = (cell->terrain_rotation + 1) & TRIAL_MAP_ROTATION_MASK;
                if (TrialEditorTerrainBrush.terrain_group == cell->terrain_group)
                    TrialEditorTerrainBrush.terrain_rotation = cell->terrain_rotation;
            } else {
                cell->object_rotation = (cell->object_rotation + 1) & TRIAL_MAP_ROTATION_MASK;
                if (TrialEditorTerrainBrush.object == cell->object)
                    TrialEditorTerrainBrush.object_rotation = cell->object_rotation;
            }
            TrialEditorTerrainChanged = 1;
            PlaySoundEffect(MENU_SOUND_EDIT, 127);
        } else if (TrialEditorRawPressedInput == MENU_BUTTON_SQUARE) {
            if (cell->object == TRIAL_MAP_NO_OBJECT) {
                cell->terrain_rotation = (cell->terrain_rotation - 1) & TRIAL_MAP_ROTATION_MASK;
                if (TrialEditorTerrainBrush.terrain_group == cell->terrain_group)
                    TrialEditorTerrainBrush.terrain_rotation = cell->terrain_rotation;
            } else {
                cell->object_rotation = (cell->object_rotation - 1) & TRIAL_MAP_ROTATION_MASK;
                if (TrialEditorTerrainBrush.object == cell->object)
                    TrialEditorTerrainBrush.object_rotation = cell->object_rotation;
            }
            TrialEditorTerrainChanged = 1;
            PlaySoundEffect(MENU_SOUND_EDIT, 127);
        }
    } else if (TrialEditorRawPressedInput == MENU_BUTTON_SQUARE) {
        if ((short)CycleTrialTerrainVariant(cell, 1))
            PlaySoundEffect(MENU_SOUND_REJECT, 127);
        else {
            TrialEditorTerrainChanged = 1;
            if (TrialEditorTerrainBrush.terrain_group == cell->terrain_group) {
                TrialEditorTerrainBrush.terrain_variant = cell->terrain_variant;
                TrialEditorTerrainBrush.terrain = cell->terrain;
                TrialEditorTerrainBrush.heights = cell->heights;
            }
            PlaySoundEffect(MENU_SOUND_EDIT, 127);
        }
    } else if (TrialEditorRawPressedInput == MENU_BUTTON_TRIANGLE) {
        if ((short)CycleTrialTerrainVariant(cell, 0))
            PlaySoundEffect(MENU_SOUND_REJECT, 127);
        else {
            TrialEditorTerrainChanged = 1;
            if (TrialEditorTerrainBrush.terrain_group == cell->terrain_group) {
                TrialEditorTerrainBrush.terrain_variant = cell->terrain_variant;
                TrialEditorTerrainBrush.terrain = cell->terrain;
                TrialEditorTerrainBrush.heights = cell->heights;
            }
            PlaySoundEffect(MENU_SOUND_EDIT, 127);
        }
    } else if (TrialEditorRawPressedInput == MENU_BUTTON_R2 ||
               ((TrialEditorHeldInput & TRIAL_EDITOR_PALETTE_BUTTONS) == MENU_BUTTON_R2 &&
                TrialEditorChoiceRepeatTicks >= TRIAL_EDITOR_REPEAT_TICKS && !(GameTick & 1))) {
        if (++TrialEditorTerrainGroupIndex > TrialTerrainGroupCount - 1)
            TrialEditorTerrainGroupIndex = 0;
        TrialEditorCellEdited = 0;
        if (TrialEditorTerrainColumn < TRIAL_EDITOR_PALETTE_COLUMNS - 1)
            TrialEditorTerrainColumn++;
        TrialEditorTerrainPreview.unknown9 = 0;
        if (TrialEditorTerrainBrush.terrain_group != TrialEditorTerrainGroupIndex) {
            TrialEditorTerrainBrush.terrain_variant = 0;
            TrialEditorTerrainBrush.terrain_rotation = 0;
            TrialEditorTerrainBrush.object_rotation = 0;
            TrialEditorTerrainBrush.terrain_group = TrialEditorTerrainGroupIndex;
            if (TrialTerrainGroups[TrialEditorTerrainGroupIndex].kind == TRIAL_TERRAIN_GROUP_OBJECT) {
                TrialEditorTerrainBrush.object =
                    TrialTerrainGroups[TrialEditorTerrainBrush.terrain_group].tiles[0];
                TrialEditorTerrainBrush.heights =
                    TrialObjectDefinitions[TrialEditorTerrainBrush.object].heights.packed;
                TrialEditorTerrainBrush.action =
                    TrialObjectDefinitions[TrialEditorTerrainBrush.object].flags;
            } else {
                TrialEditorTerrainBrush.terrain =
                    TrialTerrainGroups[TrialEditorTerrainBrush.terrain_group].tiles[0];
                TrialEditorTerrainBrush.heights =
                    TrialTerrainDefinitions[TrialEditorTerrainBrush.terrain].heights;
                TrialEditorTerrainBrush.action =
                    TrialTerrainDefinitions[TrialEditorTerrainBrush.terrain].action;
            }
        }
        PlaySoundEffect(MENU_SOUND_CURSOR, 127);
    } else if (TrialEditorRawPressedInput == MENU_BUTTON_L2 ||
               ((TrialEditorHeldInput & TRIAL_EDITOR_PALETTE_BUTTONS) == MENU_BUTTON_L2 &&
                TrialEditorChoiceRepeatTicks >= TRIAL_EDITOR_REPEAT_TICKS && !(GameTick & 1))) {
        if (--TrialEditorTerrainGroupIndex < 0)
            TrialEditorTerrainGroupIndex = TrialTerrainGroupCount - 1;
        TrialEditorCellEdited = 0;
        if (TrialEditorTerrainColumn > 0)
            TrialEditorTerrainColumn--;
        TrialEditorTerrainPreview.unknown9 = 0;
        if (TrialEditorTerrainBrush.terrain_group != TrialEditorTerrainGroupIndex) {
            TrialEditorTerrainBrush.terrain_variant = 0;
            TrialEditorTerrainBrush.terrain_rotation = 0;
            TrialEditorTerrainBrush.object_rotation = 0;
            TrialEditorTerrainBrush.terrain_group = TrialEditorTerrainGroupIndex;
            if (TrialTerrainGroups[TrialEditorTerrainGroupIndex].kind == TRIAL_TERRAIN_GROUP_OBJECT) {
                TrialEditorTerrainBrush.object =
                    TrialTerrainGroups[TrialEditorTerrainBrush.terrain_group].tiles[0];
                TrialEditorTerrainBrush.heights =
                    TrialObjectDefinitions[TrialEditorTerrainBrush.object].heights.packed;
                TrialEditorTerrainBrush.action =
                    TrialObjectDefinitions[TrialEditorTerrainBrush.object].flags;
            } else {
                TrialEditorTerrainBrush.terrain =
                    TrialTerrainGroups[TrialEditorTerrainBrush.terrain_group].tiles[0];
                TrialEditorTerrainBrush.heights =
                    TrialTerrainDefinitions[TrialEditorTerrainBrush.terrain].heights;
                TrialEditorTerrainBrush.action =
                    TrialTerrainDefinitions[TrialEditorTerrainBrush.terrain].action;
            }
        }
        PlaySoundEffect(MENU_SOUND_CURSOR, 127);
    } else if (TrialEditorRawPressedInput == MENU_BUTTON_CONFIRM ||
               ((TrialEditorRawInput & TRIAL_EDITOR_FACE_BUTTONS) == MENU_BUTTON_CONFIRM &&
                   TrialEditorCursorMoved)) {
        if (TrialEditorCellEdited && !TrialEditorCursorMoved) {
            if ((short)CycleTrialTerrainVariant(cell, 0))
                PlaySoundEffect(MENU_SOUND_REJECT, 127);
            else {
                TrialEditorTerrainChanged = 1;
                /* Variant cycling deliberately leaves the brush action intact. */
                TrialEditorTerrainBrush.terrain_variant = cell->terrain_variant;
                TrialEditorTerrainBrush.terrain = cell->terrain;
                TrialEditorTerrainBrush.heights = cell->heights;
                PlaySoundEffect(MENU_SOUND_EDIT, 127);
            }
        } else if (CanPlaceTrialTerrain(TrialEditorCursor[0], TrialEditorCursor[1],
                    TrialTerrainGroups[TrialEditorTerrainGroupIndex].kind)) {
            if (TrialTerrainGroups[TrialEditorTerrainGroupIndex].kind == TRIAL_TERRAIN_GROUP_OBJECT) {
                if (TrialLayoutObjectCount < TRIAL_MAP_OBJECT_LIMIT &&
                    cell->object == TRIAL_MAP_NO_OBJECT) {
                    cell->object = TrialTerrainGroups[TrialEditorTerrainGroupIndex].tiles[0];
                    cell->object_rotation = TrialEditorTerrainBrush.object_rotation;
                    TrialLayoutObjectCount++;
                    PlaySoundEffect(MENU_SOUND_EDIT, 127);
                } else
                    PlaySoundEffect(MENU_SOUND_REJECT, 127);
            } else {
                cell->terrain_group = TrialEditorTerrainBrush.terrain_group;
                cell->terrain_variant = TrialEditorTerrainBrush.terrain_variant;
                cell->terrain_rotation = TrialEditorTerrainBrush.terrain_rotation;
                ApplyTrialTerrainVariant(cell,
                    &TrialTerrainGroups[cell->terrain_group]);
                if (cell->object != TRIAL_MAP_NO_OBJECT) {
                    if ((TrialObjectDefinitions[cell->object].flags & TRIAL_OBJECT_ACTION_MASK) == TRIAL_OBJECT_SINKING_FLOOR &&
                        !(cell->action & TRIAL_TERRAIN_PIT)) {
                        cell->object = TRIAL_MAP_NO_OBJECT;
                        TrialLayoutObjectCount--;
                    } else if (((TrialObjectDefinitions[cell->object].flags & TRIAL_OBJECT_ACTION_MASK) ==
                                TRIAL_OBJECT_BREAKING_FLOOR && !(cell->action & TRIAL_TERRAIN_PIT)) ||
                               (cell->action & TRIAL_TERRAIN_OBJECT_EXCLUSIONS)) {
                        cell->object = TRIAL_MAP_NO_OBJECT;
                        TrialLayoutObjectCount--;
                    }
                }
                TrialEditorCellEdited = 1;
                TrialEditorTerrainChanged = 1;
                TrialEditorTerrainBrush = *cell;
                PlaySoundEffect(MENU_SOUND_EDIT, 127);
            }
        } else
            PlaySoundEffect(MENU_SOUND_REJECT, 127);
    } else if (TrialEditorRawPressedInput == MENU_BUTTON_CANCEL ||
               ((TrialEditorRawInput & TRIAL_EDITOR_FACE_BUTTONS) == MENU_BUTTON_CANCEL &&
                   TrialEditorCursorMoved)) {
        if (cell->object != TRIAL_MAP_NO_OBJECT) {
            /* Object edits retain both terrain-change and repeated-paint flags. */
            TrialLayoutObjectCount--;
            cell->object = TRIAL_MAP_NO_OBJECT;
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
        } else {
            if (cell->terrain_group != 0 || cell->terrain_variant != 0)
                PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            cell->terrain_group = 0;
            cell->terrain_variant = 0;
            ApplyTrialTerrainVariant(cell, TrialTerrainGroups);
            TrialEditorTerrainChanged = 1;
            TrialEditorCellEdited = 0;
        }
    }
    if ((TrialEditorHeldInput & TRIAL_EDITOR_PALETTE_BUTTONS) == MENU_BUTTON_L2 ||
        (TrialEditorHeldInput & TRIAL_EDITOR_PALETTE_BUTTONS) == MENU_BUTTON_R2)
        TrialEditorChoiceRepeatTicks++;
    else
        TrialEditorChoiceRepeatTicks = 0;
}
