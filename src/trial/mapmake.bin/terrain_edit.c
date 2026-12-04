#include "trial_editor.h"
#include "audio.h"
#include "graphics.h"

void EditTrialTerrain(TrialMapCell *cell)
{
    if (TrialEditorRawInput & 0x800) {
        if (TrialEditorRawPressedInput == 0x1000) {
            if (cell->object == 63) {
                cell->terrain_rotation = (cell->terrain_rotation + 1) & 3;
                if (TrialEditorTerrainBrush.terrain_group == cell->terrain_group)
                    TrialEditorTerrainBrush.terrain_rotation = cell->terrain_rotation;
            } else {
                cell->object_rotation = (cell->object_rotation + 1) & 3;
                if (TrialEditorTerrainBrush.object == cell->object)
                    TrialEditorTerrainBrush.object_rotation = cell->object_rotation;
            }
            TrialEditorTerrainChanged = 1;
            PlaySoundEffect(7, 127);
        } else if (TrialEditorRawPressedInput == 0x8000) {
            if (cell->object == 63) {
                cell->terrain_rotation = (cell->terrain_rotation - 1) & 3;
                if (TrialEditorTerrainBrush.terrain_group == cell->terrain_group)
                    TrialEditorTerrainBrush.terrain_rotation = cell->terrain_rotation;
            } else {
                cell->object_rotation = (cell->object_rotation - 1) & 3;
                if (TrialEditorTerrainBrush.object == cell->object)
                    TrialEditorTerrainBrush.object_rotation = cell->object_rotation;
            }
            TrialEditorTerrainChanged = 1;
            PlaySoundEffect(7, 127);
        }
    } else if (TrialEditorRawPressedInput == 0x8000) {
        if ((short)CycleTrialTerrainVariant(cell, 1))
            PlaySoundEffect(6, 127);
        else {
            TrialEditorTerrainChanged = 1;
            if (TrialEditorTerrainBrush.terrain_group == cell->terrain_group) {
                TrialEditorTerrainBrush.terrain_variant = cell->terrain_variant;
                TrialEditorTerrainBrush.terrain = cell->terrain;
                TrialEditorTerrainBrush.heights = cell->heights;
            }
            PlaySoundEffect(7, 127);
        }
    } else if (TrialEditorRawPressedInput == 0x1000) {
        if ((short)CycleTrialTerrainVariant(cell, 0))
            PlaySoundEffect(6, 127);
        else {
            TrialEditorTerrainChanged = 1;
            if (TrialEditorTerrainBrush.terrain_group == cell->terrain_group) {
                TrialEditorTerrainBrush.terrain_variant = cell->terrain_variant;
                TrialEditorTerrainBrush.terrain = cell->terrain;
                TrialEditorTerrainBrush.heights = cell->heights;
            }
            PlaySoundEffect(7, 127);
        }
    } else if (TrialEditorRawPressedInput == 0x200 ||
               ((TrialEditorHeldInput & 0x300) == 0x200 &&
                TrialEditorChoiceRepeatTicks >= 11 && !(GameTick & 1))) {
        if (++TrialEditorTerrainGroupIndex > TrialTerrainGroupCount - 1)
            TrialEditorTerrainGroupIndex = 0;
        TrialEditorCellEdited = 0;
        if (TrialEditorTerrainColumn < 4)
            TrialEditorTerrainColumn++;
        TrialEditorTerrainPreview.unknown9 = 0;
        if (TrialEditorTerrainBrush.terrain_group != TrialEditorTerrainGroupIndex) {
            TrialEditorTerrainBrush.terrain_variant = 0;
            TrialEditorTerrainBrush.terrain_rotation = 0;
            TrialEditorTerrainBrush.object_rotation = 0;
            TrialEditorTerrainBrush.terrain_group = TrialEditorTerrainGroupIndex;
            if (TrialTerrainGroups[TrialEditorTerrainGroupIndex].kind == 64) {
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
        PlaySoundEffect(4, 127);
    } else if (TrialEditorRawPressedInput == 0x100 ||
               ((TrialEditorHeldInput & 0x300) == 0x100 &&
                TrialEditorChoiceRepeatTicks >= 11 && !(GameTick & 1))) {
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
            if (TrialTerrainGroups[TrialEditorTerrainGroupIndex].kind == 64) {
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
        PlaySoundEffect(4, 127);
    } else if (TrialEditorRawPressedInput == 0x2000 ||
               ((TrialEditorRawInput & 0xf000) == 0x2000 && TrialEditorCursorMoved)) {
        if (TrialEditorCellEdited && !TrialEditorCursorMoved) {
            if ((short)CycleTrialTerrainVariant(cell, 0))
                PlaySoundEffect(6, 127);
            else {
                TrialEditorTerrainChanged = 1;
                /* Variant cycling deliberately leaves the brush action intact. */
                TrialEditorTerrainBrush.terrain_variant = cell->terrain_variant;
                TrialEditorTerrainBrush.terrain = cell->terrain;
                TrialEditorTerrainBrush.heights = cell->heights;
                PlaySoundEffect(7, 127);
            }
        } else if (CanPlaceTrialTerrain(TrialEditorCursor[0], TrialEditorCursor[1],
                    TrialTerrainGroups[TrialEditorTerrainGroupIndex].kind)) {
            if (TrialTerrainGroups[TrialEditorTerrainGroupIndex].kind == 64) {
                if (TrialLayoutObjectCount < 63 && cell->object == 63) {
                    cell->object = TrialTerrainGroups[TrialEditorTerrainGroupIndex].tiles[0];
                    cell->object_rotation = TrialEditorTerrainBrush.object_rotation;
                    TrialLayoutObjectCount++;
                    PlaySoundEffect(7, 127);
                } else
                    PlaySoundEffect(6, 127);
            } else {
                cell->terrain_group = TrialEditorTerrainBrush.terrain_group;
                cell->terrain_variant = TrialEditorTerrainBrush.terrain_variant;
                cell->terrain_rotation = TrialEditorTerrainBrush.terrain_rotation;
                ApplyTrialTerrainVariant(cell,
                    &TrialTerrainGroups[cell->terrain_group]);
                if (cell->object != 63) {
                    if ((TrialObjectDefinitions[cell->object].flags & 0xf000) == 0x1000 &&
                        !(cell->action & 0x40)) {
                        cell->object = 63;
                        TrialLayoutObjectCount--;
                    } else if (((TrialObjectDefinitions[cell->object].flags & 0xf000) ==
                                0x2000 && !(cell->action & 0x40)) || (cell->action & 0x4ce)) {
                        cell->object = 63;
                        TrialLayoutObjectCount--;
                    }
                }
                TrialEditorCellEdited = 1;
                TrialEditorTerrainChanged = 1;
                TrialEditorTerrainBrush = *cell;
                PlaySoundEffect(7, 127);
            }
        } else
            PlaySoundEffect(6, 127);
    } else if (TrialEditorRawPressedInput == 0x4000 ||
               ((TrialEditorRawInput & 0xf000) == 0x4000 && TrialEditorCursorMoved)) {
        if (cell->object != 63) {
            /* Object edits retain both terrain-change and repeated-paint flags. */
            TrialLayoutObjectCount--;
            cell->object = 63;
            PlaySoundEffect(3, 127);
        } else {
            if (cell->terrain_group != 0 || cell->terrain_variant != 0)
                PlaySoundEffect(3, 127);
            cell->terrain_group = 0;
            cell->terrain_variant = 0;
            ApplyTrialTerrainVariant(cell, TrialTerrainGroups);
            TrialEditorTerrainChanged = 1;
            TrialEditorCellEdited = 0;
        }
    }
    if ((TrialEditorHeldInput & 0x300) == 0x100 ||
        (TrialEditorHeldInput & 0x300) == 0x200)
        TrialEditorChoiceRepeatTicks++;
    else
        TrialEditorChoiceRepeatTicks = 0;
}
