#include "trial_editor.h"
#include "audio.h"

void MoveTrialEditorCursor(void)
{
    unsigned short buttons = TrialEditorInput & 0xf0;
    unsigned short held = TrialEditorHeldInput & 0xf0;

    /* Only cardinal input words move. The repeat counter can keep advancing
     * at a map edge; patrol mode suppresses its increment, not the move test. */
    TrialEditorCursorMoved = 0;
    if (buttons == PAD_LEFT) {
        if (TrialEditorPressedInput == PAD_LEFT || (held == PAD_LEFT &&
            TrialEditorRepeatTicks >= 11 && !(GameTick & 1))) {
            if (TrialEditorCursor[0] != 0) {
                TrialEditorCursor[0]--;
                TrialEditorEye.vx -= 1000;
                TrialEditorTarget.vx -= 1000;
                TrialEditorCellEdited = 0;
                TrialEditorCursorMoved = 1;
                if (!(TrialEditorRawInput & 0x4000))
                    PlaySoundEffect(18, 127);
            }
        }
        if (held == PAD_LEFT && TrialEditorMode != TRIAL_EDITOR_PATROLS)
            TrialEditorRepeatTicks++;
    } else if (buttons == PAD_RIGHT) {
        if (TrialEditorPressedInput == PAD_RIGHT || (held == PAD_RIGHT &&
            TrialEditorRepeatTicks >= 11 && !(GameTick & 1))) {
            if (TrialEditorCursor[0] != 31) {
                TrialEditorCursor[0]++;
                TrialEditorEye.vx += 1000;
                TrialEditorTarget.vx += 1000;
                TrialEditorCellEdited = 0;
                TrialEditorCursorMoved = 1;
                if (!(TrialEditorRawInput & 0x4000))
                    PlaySoundEffect(18, 127);
            }
        }
        if (held == PAD_RIGHT && TrialEditorMode != TRIAL_EDITOR_PATROLS)
            TrialEditorRepeatTicks++;
    }
    if (buttons == PAD_UP) {
        if (TrialEditorPressedInput == PAD_UP || (held == PAD_UP &&
            TrialEditorRepeatTicks >= 11 && !(GameTick & 1))) {
            if (TrialEditorCursor[1] != 0) {
                TrialEditorCursor[1]--;
                TrialEditorEye.vz += 1000;
                TrialEditorTarget.vz += 1000;
                TrialEditorCellEdited = 0;
                TrialEditorCursorMoved = 1;
                if (!(TrialEditorRawInput & 0x4000))
                    PlaySoundEffect(18, 127);
            }
        }
        if (held == PAD_UP && TrialEditorMode != TRIAL_EDITOR_PATROLS)
            TrialEditorRepeatTicks++;
    } else if (buttons == PAD_DOWN) {
        if (TrialEditorPressedInput == PAD_DOWN || (held == PAD_DOWN &&
            TrialEditorRepeatTicks >= 11 && !(GameTick & 1))) {
            if (TrialEditorCursor[1] != 31) {
                TrialEditorCursor[1]++;
                TrialEditorEye.vz -= 1000;
                TrialEditorTarget.vz -= 1000;
                TrialEditorCellEdited = 0;
                TrialEditorCursorMoved = 1;
                if (!(TrialEditorRawInput & 0x4000))
                    PlaySoundEffect(18, 127);
            }
        }
        if (held == PAD_DOWN && TrialEditorMode != TRIAL_EDITOR_PATROLS)
            TrialEditorRepeatTicks++;
    }
    if (!(TrialEditorHeldInput & 0xf0))
        TrialEditorRepeatTicks = 0;
    if (TrialEditorCursorMoved)
        UpdateTrialEditorView();
}
