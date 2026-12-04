#include "trial_editor.h"
#include "menu.h"
#include "audio.h"

void MoveTrialEditorCursor(void)
{
    unsigned short buttons = TrialEditorInput & PAD_DIRECTIONS;
    unsigned short held = TrialEditorHeldInput & PAD_DIRECTIONS;

    /* Only cardinal input words move. The repeat counter can keep advancing
     * at a map edge; patrol mode suppresses its increment, not the move test. */
    TrialEditorCursorMoved = 0;
    if (buttons == PAD_LEFT) {
        if (TrialEditorPressedInput == PAD_LEFT || (held == PAD_LEFT &&
            TrialEditorRepeatTicks >= TRIAL_EDITOR_REPEAT_TICKS && !(GameTick & 1))) {
            if (TrialEditorCursor[0] != 0) {
                TrialEditorCursor[0]--;
                TrialEditorEye.vx -= 1000;
                TrialEditorTarget.vx -= 1000;
                TrialEditorCellEdited = 0;
                TrialEditorCursorMoved = 1;
                if (!(TrialEditorRawInput & MENU_BUTTON_CANCEL))
                    PlaySoundEffect(18, 127);
            }
        }
        if (held == PAD_LEFT && TrialEditorMode != TRIAL_EDITOR_PATROLS)
            TrialEditorRepeatTicks++;
    } else if (buttons == PAD_RIGHT) {
        if (TrialEditorPressedInput == PAD_RIGHT || (held == PAD_RIGHT &&
            TrialEditorRepeatTicks >= TRIAL_EDITOR_REPEAT_TICKS && !(GameTick & 1))) {
            if (TrialEditorCursor[0] != TRIAL_MAP_COLUMNS - 1) {
                TrialEditorCursor[0]++;
                TrialEditorEye.vx += 1000;
                TrialEditorTarget.vx += 1000;
                TrialEditorCellEdited = 0;
                TrialEditorCursorMoved = 1;
                if (!(TrialEditorRawInput & MENU_BUTTON_CANCEL))
                    PlaySoundEffect(18, 127);
            }
        }
        if (held == PAD_RIGHT && TrialEditorMode != TRIAL_EDITOR_PATROLS)
            TrialEditorRepeatTicks++;
    }
    if (buttons == PAD_UP) {
        if (TrialEditorPressedInput == PAD_UP || (held == PAD_UP &&
            TrialEditorRepeatTicks >= TRIAL_EDITOR_REPEAT_TICKS && !(GameTick & 1))) {
            if (TrialEditorCursor[1] != 0) {
                TrialEditorCursor[1]--;
                TrialEditorEye.vz += 1000;
                TrialEditorTarget.vz += 1000;
                TrialEditorCellEdited = 0;
                TrialEditorCursorMoved = 1;
                if (!(TrialEditorRawInput & MENU_BUTTON_CANCEL))
                    PlaySoundEffect(18, 127);
            }
        }
        if (held == PAD_UP && TrialEditorMode != TRIAL_EDITOR_PATROLS)
            TrialEditorRepeatTicks++;
    } else if (buttons == PAD_DOWN) {
        if (TrialEditorPressedInput == PAD_DOWN || (held == PAD_DOWN &&
            TrialEditorRepeatTicks >= TRIAL_EDITOR_REPEAT_TICKS && !(GameTick & 1))) {
            if (TrialEditorCursor[1] != TRIAL_MAP_ROWS - 1) {
                TrialEditorCursor[1]++;
                TrialEditorEye.vz -= 1000;
                TrialEditorTarget.vz -= 1000;
                TrialEditorCellEdited = 0;
                TrialEditorCursorMoved = 1;
                if (!(TrialEditorRawInput & MENU_BUTTON_CANCEL))
                    PlaySoundEffect(18, 127);
            }
        }
        if (held == PAD_DOWN && TrialEditorMode != TRIAL_EDITOR_PATROLS)
            TrialEditorRepeatTicks++;
    }
    if (!(TrialEditorHeldInput & PAD_DIRECTIONS))
        TrialEditorRepeatTicks = 0;
    if (TrialEditorCursorMoved)
        UpdateTrialEditorView();
}
