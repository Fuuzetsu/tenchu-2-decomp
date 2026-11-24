#include "trial_editor.h"
#include "audio.h"

int ControlTrialEditorTools(TrialMapCell *cell)
{
    int exit = 0;

    ControlTrialEditorCamera(1);
    if (!(TrialEditorRawInput & 0x400)) {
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
    if (TrialEditorRawPressedInput == 1) {
        if (TrialEditorMode != TRIAL_EDITOR_PATROLS) {
            exit = 1;
            PlaySoundEffect(0, 127);
        }
    } else if (TrialEditorRawPressedInput == 8) {
        if (TrialEditorMode != TRIAL_EDITOR_PATROLS) {
            TrialEditorMode ^= 1;
            PlaySoundEffect(2, 127);
            if (TrialEditorMode == TRIAL_EDITOR_ACTORS)
                ValidateTrialPatrols();
        }
    }
    return exit;
}
