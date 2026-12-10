#include "trial_editor.h"
#include "menu.h"
#include "pad.h"
#include "audio.h"
#include "executable.h"

void ShowTrialEditorHelp(void)
{
    unsigned short buttons, pressed;

    buttons = ReadPadPorts();
    for (;;) {
        pressed = buttons;
        buttons = ReadPadPorts();
        pressed = buttons & (pressed ^ buttons);
        if (buttons == (MENU_BUTTON_SELECT | MENU_BUTTON_START)) {
            if (++TrialEditorResetTicks >= 60)
                LaunchExecutable(TrialEditorMenuExecutable, 0);
        } else
            TrialEditorResetTicks = 0;
        if (pressed & MENU_BUTTON_CANCEL) {
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            break;
        }
        DrawBackground(TrialEditorHelpBackground, 1);
        PresentFrame(2);
    }
}
