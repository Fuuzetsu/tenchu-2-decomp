#include "trial_editor.h"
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
        if (buttons == 9) {
            if (++TrialEditorResetTicks >= 60)
                LaunchExecutable(TrialEditorMenuExecutable, 0);
        } else
            TrialEditorResetTicks = 0;
        if (pressed & 0x4000) {
            PlaySoundEffect(3, 127);
            break;
        }
        DrawBackground(TrialEditorHelpBackground, 1);
        PresentFrame(2);
    }
}
