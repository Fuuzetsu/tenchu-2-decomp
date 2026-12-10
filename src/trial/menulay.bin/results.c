#include "trial_menu_overlay.h"
#include "menu.h"
#include "audio.h"

int UpdateTrialResults(void)
{
    int result = TRIAL_MENU_RESULTS;
    TrialMenuImageLayout *layout = TrialMenuResultsLayout;
    GsSPRITE *sprite;
    TrialMenuMissionSettings *settings;
    int i;
    short y;

    if (!TrialMenuResultsInputDisabled) {
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            result = TRIAL_MENU_RESULTS_SAVE;
            TrialMenuInitializePage = 1;
        } else if (TrialMenuPressedInput & MENU_BUTTON_START) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            result = TRIAL_MENU_REPLAY;
        }
    }
    DrawBackground(TrialMenuPageBackground, 2047);
    DrawTrialMenuImageLayout(layout);
    DrawMenuButtonPrompts(MENU_PROMPT_START_RETRY, MENU_PROMPT_CIRCLE_FINISH, MENU_PROMPT_NONE);
    MenuFontSprite->r = 128;
    MenuFontSprite->g = 64;
    MenuFontSprite->b = 64;
    DrawTrialMenuTime(MissionStats->elapsed_time, -80, -40, 1);
    MenuFontSprite->r = 128;
    MenuFontSprite->g = 128;
    MenuFontSprite->b = 128;
    if (!TrialMenuSelectedPath && TrialMenuRecordIndex >= 0) {
        sprite = GetTrialMenuSprite(54);
        sprite->x = 40;
        sprite->y = -60;
        DrawSprite(sprite, 1);
        DrawTrialRecordCode(TrialMenuRecordCode, 32, -48, 0x808080);
    }
    DrawTrialMenuNumber(MissionStats->stealth_kills, -125, 4);
    DrawTrialMenuNumber(MissionStats->combat_kills, -67, 4);
    DrawTrialMenuNumber(MissionStats->detections, -9, 4);
    DrawTrialMenuNumber(MissionStats->innocents, 49, 4);
    /* The results page interprets both effort fields as signed halfwords. */
    DrawTrialMenuNumber((short)MissionStats->effort, 107, 4);
    settings = &TrialMissionSettingsData;
    for (i = 0; i < 3; i++) {
        if (i == TrialMenuRecordIndex) {
            MenuFontSprite->r = 128;
            MenuFontSprite->g = 64;
            MenuFontSprite->b = 64;
        } else {
            MenuFontSprite->r = 128;
            MenuFontSprite->g = 128;
            MenuFontSprite->b = 128;
        }
        if (settings->records[i].time_ticks < 0)
            break;
        y = 48 + i * 18;
        DrawTrialMenuTextSpan(settings->records[i].name, -110, y, 8);
        DrawTrialMenuTime(settings->records[i].time_ticks, -30, y, 1);
        DrawTrialMenuNumber(settings->records[i].effort, 50, y);
        sprite = SliceMenuSpriteVertical(GetTrialMenuSprite(63), 3,
                                        settings->records[i].character);
        sprite->x = 120;
        sprite->y = 44 + i * 18;
        DrawSprite(sprite, 1);
    }
    MenuFontSprite->r = 128;
    MenuFontSprite->g = 128;
    MenuFontSprite->b = 128;
    return result;
}
