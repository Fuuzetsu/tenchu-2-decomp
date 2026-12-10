#include "trial_menu_overlay.h"
#include "menu.h"
#include "pad.h"
#include "audio.h"

int UpdateTrialTitleMenu(void)
{
    int result = TRIAL_MENU_TITLE;
    TrialMenuImageLayout *layout = TrialMenuTitleLayout;
    int later_ticks;
    short ticks;

    TrialMenuTitleLayout[0].x = -80;
    TrialMenuTitleLayout[1].x = -90;
    TrialMenuTitleLayout[2].x = -96;
    TrialMenuTitleLayout[0].y = TrialMenuTitleSelection * 60 - 20;
    TrialMenuTitleLayout[1].y = TrialMenuTitleSelection * 60 - 40;
    TrialMenuTitleLayout[2].y = TrialMenuTitleSelection * 60 - 36;
    if (TrialMenuTitleSlideTicks == 0) {
        if (TrialMenuTitleSelection == 0) {
            TrialMenuTitleLayout[3].r = TrialMenuTitleLayout[3].g = TrialMenuTitleLayout[3].b = 128;
            TrialMenuTitleLayout[4].r = TrialMenuTitleLayout[4].g = TrialMenuTitleLayout[4].b = 32;
            TrialMenuTitleLayout[3].blend = 0;
            TrialMenuTitleLayout[4].blend = 5;
        } else {
            TrialMenuTitleLayout[3].r = TrialMenuTitleLayout[3].g = TrialMenuTitleLayout[3].b = 32;
            TrialMenuTitleLayout[4].r = TrialMenuTitleLayout[4].g = TrialMenuTitleLayout[4].b = 128;
            TrialMenuTitleLayout[3].blend = 5;
            TrialMenuTitleLayout[4].blend = 0;
        }
        if (TrialMenuPressedInput & (PAD_UP | PAD_DOWN)) {
            TrialMenuTitleSelection ^= 1;
            TrialMenuTitleSlideTicks = 20;
            PlaySoundEffect(MENU_SOUND_CURSOR, 127);
        } else if (TrialMenuPressedInput & MENU_BUTTON_CANCEL) {
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            result = TRIAL_MENU_EXIT;
        } else if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            result = TRIAL_MENU_PLAY_LIST;
            if (TrialMenuTitleSelection)
                result = TRIAL_MENU_EDIT_LIST;
        }
    } else {
        layout = &TrialMenuTitleLayout[1];
        TrialMenuTitleLayout[3].r = TrialMenuTitleLayout[3].g = TrialMenuTitleLayout[3].b = 32;
        TrialMenuTitleLayout[4].r = TrialMenuTitleLayout[4].g = TrialMenuTitleLayout[4].b = 32;
        TrialMenuTitleLayout[3].blend = 5;
        TrialMenuTitleLayout[4].blend = 5;
        later_ticks = TrialMenuTitleSlideTicks - 10;
        if (later_ticks < 0)
            later_ticks = 0;
        ticks = TrialMenuTitleSlideTicks--;
        TrialMenuTitleLayout[2].x -= later_ticks * 10;
        TrialMenuTitleLayout[2].y -= later_ticks * 16;
        TrialMenuTitleLayout[1].x -= ticks * 10;
        TrialMenuTitleLayout[1].y -= ticks * 12;
        if (TrialMenuTitleSlideTicks == 10 || TrialMenuTitleSlideTicks == 1)
            PlaySoundEffect(MENU_SOUND_CURSOR, 127);
    }
    DrawBackground(TrialMenuPageBackground, 2047);
    DrawTrialMenuImageLayout(layout);
    DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_SELECT, MENU_PROMPT_CROSS_CANCEL, MENU_PROMPT_NONE);
    return result;
}
