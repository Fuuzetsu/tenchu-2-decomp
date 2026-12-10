#include "trial_editor.h"
#include "audio.h"
#include "pad.h"
#include "menu.h"

/* Zero keeps the menu open, -1 cancels, and 1..6 select its six commands. */
short UpdateTrialEditorCommands(void)
{
    TrialMapCell *cell;
    short result = TRIAL_EDITOR_COMMAND_PENDING;
    int i;

    cell = &TrialMapLayout[TrialEditorCursor[1]][TrialEditorCursor[0]];
    if (TrialEditorMode == TRIAL_EDITOR_TERRAIN)
        TrialEditorCommandLabelIndices[0] = 1;
    else
        TrialEditorCommandLabelIndices[0] = 0;
    if (TrialEditorRawPressedInput == MENU_BUTTON_CONFIRM) {
        result = TrialEditorCommandSelection + 1;
        PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
    } else if (TrialEditorRawPressedInput == MENU_BUTTON_CANCEL ||
               TrialEditorRawPressedInput == MENU_BUTTON_SELECT) {
        result = TRIAL_EDITOR_COMMAND_CANCEL;
        PlaySoundEffect(MENU_SOUND_CANCEL, 127);
    }
    if (TrialEditorRawPressedInput == PAD_UP) {
        TrialEditorCommandSelection = TrialEditorCommandSelection == 0 ?
            5 : TrialEditorCommandSelection - 1;
        PlaySoundEffect(MENU_SOUND_CURSOR, 127);
    } else if (TrialEditorRawPressedInput == PAD_DOWN) {
        TrialEditorCommandSelection = TrialEditorCommandSelection == 5 ?
            0 : TrialEditorCommandSelection + 1;
        PlaySoundEffect(MENU_SOUND_CURSOR, 127);
    }

    /* Terrain and actor editing use alternative labels for the first command. */
    if (TrialEditorMode == TRIAL_EDITOR_TERRAIN) {
        if (TrialEditorCommandSelection == 0)
            TrialEditorCommandLabels[1]->r = TrialEditorCommandLabels[1]->g =
                TrialEditorCommandLabels[1]->b = 128;
        else
            TrialEditorCommandLabels[1]->r = TrialEditorCommandLabels[1]->g =
                TrialEditorCommandLabels[1]->b = 64;
        DrawSprite(TrialEditorCommandLabels[1], 2);
    } else {
        if (TrialEditorCommandSelection == 0)
            TrialEditorCommandLabels[0]->r = TrialEditorCommandLabels[0]->g =
                TrialEditorCommandLabels[0]->b = 128;
        else
            TrialEditorCommandLabels[0]->r = TrialEditorCommandLabels[0]->g =
                TrialEditorCommandLabels[0]->b = 64;
        DrawSprite(TrialEditorCommandLabels[0], 2);
    }
    for (i = 2; i < 7; i++) {
        if (TrialEditorCommandSelection == i - 1)
            TrialEditorCommandLabels[i]->r = TrialEditorCommandLabels[i]->g =
                TrialEditorCommandLabels[i]->b = 128;
        else
            TrialEditorCommandLabels[i]->r = TrialEditorCommandLabels[i]->g =
                TrialEditorCommandLabels[i]->b = 64;
        DrawSprite(TrialEditorCommandLabels[i], 2);
    }
    DrawSprite(TrialEditorCommandHighlight, 3);
    DrawTrialEditorScene();
    if (TrialEditorMode == TRIAL_EDITOR_ACTORS) {
        if (cell->placement != TRIAL_MAP_NO_PLACEMENT) {
            if (TrialEditorPatrolPreviewDirection == 0) {
                TrialEditorPatrolPreviewDirection = 1;
                TrialEditorPatrolPreviewStep = 0;
            }
            DrawTrialEditorPatrol(0);
        } else {
            TrialEditorPatrolPreviewDirection = 0;
            TrialEditorPatrolPreviewStep = 0;
        }
    } else if (TrialEditorMode == TRIAL_EDITOR_PATROLS)
        DrawTrialEditorPatrol(1);
    return result;
}
