#include "trial_menu.h"
#include "screen_effect.h"
#include "menu.h"
#include "audio.h"
#include "pad.h"
#include "effect.h"
#include "executable.h"

/* The editor always exits afterward; zero requests a save first. */
short ConfirmTrialEditorSave(void)
{
    enum { HIDE_EDITOR, SHOW_PROMPT, CHOOSE_SAVE, HIDE_PROMPT, PROMPT_DONE };
    short phase = HIDE_EDITOR;
    short fade = 0;
    short choice = 0;
    unsigned short buttons, pressed;

    PresentFrame(2);
    do {
        if (phase == HIDE_EDITOR) {
            DrawTrialEditorScene();
            fade += 16;
            if (fade >= 255) {
                TrialMenuEntryHook(1);
                fade = 255;
                phase = SHOW_PROMPT;
            }
            DrawPatternedScreenBlend(fade, SCREEN_BLEND_UNIFORM, 2, 0);
        } else if (phase == SHOW_PROMPT) {
            fade -= 16;
            if (fade <= 0) {
                fade = 0;
                buttons = ReadPadPorts();
                phase = CHOOSE_SAVE;
            }
            DrawPatternedScreenBlend(fade, SCREEN_BLEND_UNIFORM, 2, 0);
        } else if (phase == CHOOSE_SAVE) {
            pressed = buttons;
            buttons = ReadPadPorts();
            pressed = buttons & (pressed ^ buttons);
            if (buttons == (MENU_BUTTON_SELECT | MENU_BUTTON_START)) {
                if (++TrialEditorResetTicks >= 60)
                    LaunchExecutable(TrialEditorMenuExecutable, 0);
            } else
                TrialEditorResetTicks = 0;
            if (pressed == PAD_UP && choice != 0) {
                choice = 0;
                PlaySoundEffect(MENU_SOUND_CURSOR, 127);
            } else if (pressed == PAD_DOWN && choice == 0) {
                choice = 1;
                PlaySoundEffect(MENU_SOUND_CURSOR, 127);
            } else if (pressed == MENU_BUTTON_CONFIRM) {
                phase = HIDE_PROMPT;
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            }
        } else if (phase == HIDE_PROMPT) {
            fade += 16;
            if (fade >= 255) {
                fade = 255;
                phase = PROMPT_DONE;
            }
            DrawPatternedScreenBlend(fade, SCREEN_BLEND_UNIFORM, 2, 0);
        }
        if (phase > HIDE_EDITOR) {
            UpdateTrialConfirmation(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_SAVE_BEFORE_EXIT],
                                    0, &choice);
            DrawBackground(TrialMenuPageBackground, 2047);
            UpdateTrialMenuButtonHints(1, -1, -1);
        }
        PresentFrame(2);
    } while (phase != PROMPT_DONE);
    return choice;
}
