#include "trial_editor.h"
#include "menu.h"
#include "audio.h"

int ControlTrialEditorTools(TrialMapCell *cell)
{
    int exit = 0;

    ControlTrialEditorCamera(1);
    if (!(TrialEditorRawInput & MENU_BUTTON_L1)) {
        /* Painting uses the preceding update's CursorMoved; movement below
         * publishes the next value after this cell has already been edited. */
        if (TrialEditorMode == TRIAL_EDITOR_TERRAIN)
            EditTrialTerrain(cell);
        else if (TrialEditorMode == TRIAL_EDITOR_ACTORS)
            EditTrialActors(cell);
        else
            EditTrialPatrol(cell);
        if (!TrialEditorSkipCursor)
            MoveTrialEditorCursor();
        TrialEditorSkipCursor = 0;
    }
    if (TrialEditorRawPressedInput == MENU_BUTTON_SELECT) {
        if (TrialEditorMode != TRIAL_EDITOR_PATROLS) {
            exit = 1;
            PlaySoundEffect(0, 127);
        }
    } else if (TrialEditorRawPressedInput == MENU_BUTTON_START) {
        if (TrialEditorMode != TRIAL_EDITOR_PATROLS) {
            TrialEditorMode ^= 1;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            if (TrialEditorMode == TRIAL_EDITOR_ACTORS)
                ValidateTrialPatrols();
        }
    }
    return exit;
}
