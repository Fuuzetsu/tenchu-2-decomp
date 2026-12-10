#include "trial_menu.h"
#include "menu.h"
#include "pad.h"
#include "audio.h"

char *strncpy(char *destination, const char *source, unsigned int count);

static inline void SetSettingsTextColor(int red, int green, int blue)
{
    MenuFontSprite->r = red;
    MenuFontSprite->g = green;
    MenuFontSprite->b = blue;
}

int UpdateTrialMissionSettings(void)
{
    int result = TRIAL_MENU_MISSION_SETTINGS;
    /* Title storage/copying uses 32 bytes, but editing is limited to 24. */
    short text_lengths[3] = {24, 16, 8};
    short widths[8];
    int i, available_maps;
    TrialMenuMissionSettings *settings = &TrialMenuWorkingSettings;
    TrialMenuImageLayout *layout = TrialMenuSettingsLayout;

    for (i = 0, available_maps = 0; i < TRIAL_MAP_COUNT; i++)
        if (TrialMenuPresetUnlocked[TRIAL_PRESET_MAP_UNLOCK_BASE + i])
            available_maps++;
    if (TrialMenuSettingsTextPending == 1 && TrialMenuNameAccepted) {
        switch (TrialMenuSettingRow) {
        case TRIAL_SETTING_TITLE:
            strncpy(settings->title, TrialMenuName, 32);
            break;
        case TRIAL_SETTING_AUTHOR:
            strncpy(settings->author, TrialMenuName, 16);
            break;
        case TRIAL_SETTING_PASSWORD:
            strncpy(settings->password, TrialMenuName, 8);
            break;
        }
        TrialMenuNameAccepted = 0;
        TrialMenuSettingsTextPending = 0;
    }
    if (!TrialMenuSettingsTextPending) {
        if (TrialMenuSettingsChanged && TrialMenuSettingRow == TRIAL_SETTING_MAP)
            TrialMenuSettingRow = TRIAL_SETTING_OBJECTIVE;
        if (TrialMenuPressedInput & MENU_BUTTON_CANCEL) {
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            result = TRIAL_MENU_EDIT_LIST;
            if (TrialMenuEntryMode == TRIAL_MENU_MISSION_SETTINGS)
                result = TRIAL_MENU_CANCEL_SETTINGS;
        } else if ((TrialMenuPressedInput & MENU_BUTTON_CONFIRM)
                   && TrialMenuSettingRow < TRIAL_SETTING_MAP) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            switch (TrialMenuSettingRow) {
            case TRIAL_SETTING_TITLE:
                FillTrialMenuSpaces(TrialMenuName, TRIAL_MENU_NAME_BYTES);
                strncpy(TrialMenuName, settings->title, 32);
                TrialMenuNameSprite = *GetTrialMenuSprite(29);
                TrialMenuNameSprite.x = 0;
                TrialMenuNameSprite.y = -88;
                TrialMenuNameSprite.attribute |= 0x40000000;
                break;
            case TRIAL_SETTING_AUTHOR:
                FillTrialMenuSpaces(TrialMenuName, TRIAL_MENU_NAME_BYTES);
                strncpy(TrialMenuName, settings->author, 16);
                TrialMenuNameSprite = *GetTrialMenuSprite(23);
                TrialMenuNameSprite.x = 0;
                TrialMenuNameSprite.y = -88;
                TrialMenuNameSprite.attribute |= 0x40000000;
                break;
            case TRIAL_SETTING_PASSWORD:
                FillTrialMenuSpaces(TrialMenuName, TRIAL_MENU_NAME_BYTES);
                strncpy(TrialMenuName, settings->password, 8);
                TrialMenuNameSprite = *GetTrialMenuSprite(24);
                TrialMenuNameSprite.x = 0;
                TrialMenuNameSprite.y = -88;
                TrialMenuNameSprite.attribute |= 0x40000000;
                break;
            }
            TrialMenuNameAccepted = 0;
            TrialMenuNameLength = text_lengths[TrialMenuSettingRow];
            TrialMenuSettingsTextPending = 1;
            result = TRIAL_MENU_NAME_ENTRY;
        } else if (TrialMenuPressedInput & MENU_BUTTON_START) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            result = TRIAL_MENU_EDIT_SELECTED_MISSION;
        } else if (TrialMenuPressedInput & PAD_UP) {
            TrialMenuSettingRow--;
            if (TrialMenuSettingRow < 0)
                TrialMenuSettingRow = 0;
            else {
                if (TrialMenuSettingsChanged && TrialMenuSettingRow == TRIAL_SETTING_MAP)
                    TrialMenuSettingRow = TRIAL_SETTING_PASSWORD;
                PlaySoundEffect(MENU_SOUND_CURSOR_ALT, 127);
            }
        } else if (TrialMenuPressedInput & PAD_DOWN) {
            TrialMenuSettingRow++;
            if (TrialMenuSettingRow > TRIAL_SETTING_TIME_LIMIT)
                TrialMenuSettingRow = TRIAL_SETTING_TIME_LIMIT;
            else {
                if (TrialMenuSettingsChanged && TrialMenuSettingRow == TRIAL_SETTING_MAP)
                    TrialMenuSettingRow = TRIAL_SETTING_OBJECTIVE;
                PlaySoundEffect(MENU_SOUND_CURSOR_ALT, 127);
            }
        } else if ((TrialMenuPressedInput & (PAD_LEFT | PAD_RIGHT | MENU_BUTTON_CONFIRM))
                   && (TrialMenuSettingRow >= TRIAL_SETTING_OBJECTIVE
                       || (TrialMenuSettingRow == TRIAL_SETTING_MAP && available_maps > 1))) {
            PlaySoundEffect(MENU_SOUND_CURSOR, 127);
            /* The original narrows the option index before its jump table. */
            switch ((short)(TrialMenuSettingRow - TRIAL_SETTING_MAP)) {
            case 0: /* Map. */
                if (!TrialMenuSettingsChanged) {
                    if (!(TrialMenuPressedInput & PAD_LEFT)) {
                        do {
                            settings->map = (settings->map + 1) % TRIAL_MAP_COUNT;
                        } while (!TrialMenuPresetUnlocked[TRIAL_PRESET_MAP_UNLOCK_BASE + settings->map]);
                    } else {
                        do {
                            settings->map = (settings->map + (TRIAL_MAP_COUNT - 1)) % TRIAL_MAP_COUNT;
                        } while (!TrialMenuPresetUnlocked[TRIAL_PRESET_MAP_UNLOCK_BASE + settings->map]);
                    }
                }
                break;
            case 1: /* Objective. */
                if (!(TrialMenuPressedInput & PAD_LEFT))
                    settings->flags = (settings->flags & ~TRIAL_MISSION_OBJECTIVE_MASK)
                        | (((settings->flags & TRIAL_MISSION_OBJECTIVE_MASK) + 1)
                           % TRIAL_OBJECTIVE_COUNT);
                else
                    settings->flags = (settings->flags & ~TRIAL_MISSION_OBJECTIVE_MASK)
                        | (((settings->flags & TRIAL_MISSION_OBJECTIVE_MASK)
                            + (TRIAL_OBJECTIVE_COUNT - 1)) % TRIAL_OBJECTIVE_COUNT);
                break;
            case 2: /* Character restriction; zero permits every character. */
                if (!(TrialMenuPressedInput & PAD_LEFT)) {
                    if (SaveState->game_flags & GAME_FLAG_TATSUMARU_UNLOCKED) {
                        settings->character_option = (settings->character_option + 1) % 4;
                        if (settings->character_option == TRIAL_CHARACTER_AYAME && !SaveState->records[ACTOR_KIND_AYAME][0].time_tenths)
                            settings->character_option = TRIAL_CHARACTER_TATSUMARU;
                    } else {
                        settings->character_option = (settings->character_option + 1) % 3;
                        if (settings->character_option == TRIAL_CHARACTER_AYAME && !SaveState->records[ACTOR_KIND_AYAME][0].time_tenths)
                            settings->character_option = TRIAL_CHARACTER_ANY;
                    }
                } else {
                    if (SaveState->game_flags & GAME_FLAG_TATSUMARU_UNLOCKED) {
                        settings->character_option = (settings->character_option + 3) % 4;
                        if (settings->character_option == TRIAL_CHARACTER_AYAME && !SaveState->records[ACTOR_KIND_AYAME][0].time_tenths)
                            settings->character_option = TRIAL_CHARACTER_RIKIMARU;
                    } else {
                        settings->character_option = (settings->character_option + 2) % 3;
                        if (settings->character_option == TRIAL_CHARACTER_AYAME && !SaveState->records[ACTOR_KIND_AYAME][0].time_tenths)
                            settings->character_option = TRIAL_CHARACTER_RIKIMARU;
                    }
                }
                break;
            case 3: /* Detection fails the mission. */
                settings->flags ^= TRIAL_MISSION_REQUIRE_STEALTH;
                break;
            case 4: /* Seconds, in thirty-second steps through twenty minutes. */
                if (!(TrialMenuPressedInput & PAD_LEFT)) {
                    settings->time_limit_seconds += 30;
                    if (settings->time_limit_seconds > 1200)
                        settings->time_limit_seconds = 0;
                } else {
                    settings->time_limit_seconds -= 30;
                    if (settings->time_limit_seconds < 0)
                        settings->time_limit_seconds = 1200;
                }
                break;
            }
        }
    }

    DrawBackground(TrialMenuPageBackground, 2047);
    TrialMenuSettingsLayout[1].y = TrialMenuSettingRow * 18 - 54;
    widths[0] = DrawTrialMenuTextSpan(settings->title, MENU_TEXT_MEASURE, MENU_TEXT_MEASURE, 32) + 8;
    DrawTrialMenuTextSpan(settings->title, -48, -51, 32);
    DrawTrialMenuTextSpan(settings->author, -48, -33, 16);
    if (settings->password[0])
        DrawTrialMenuTextSpan(TrialMenuFileMessages[3], -48, -15, 8);
    if (!TrialMenuSettingsChanged)
        DrawMenuText(TrialMenuMapNames[settings->map], -48, 3);
    else {
        SetSettingsTextColor(64, 80, 112);
        DrawMenuText(TrialMenuMapNames[settings->map], -48, 3);
        SetSettingsTextColor(128, 128, 128);
    }
    DrawMenuText(TrialMenuObjectiveNames[settings->flags & TRIAL_MISSION_OBJECTIVE_MASK], -48, 21);
    DrawMenuText(TrialMenuCharacterNames[settings->character_option], -48, 39);
    if (settings->flags & TRIAL_MISSION_REQUIRE_STEALTH)
        DrawMenuText(TrialMenuCommonLabels[TRIAL_MENU_LABEL_STEALTH_REQUIRED],
                     -48, 57);
    else
        DrawMenuText(TrialMenuCommonLabels[TRIAL_MENU_LABEL_STEALTH_OPTIONAL],
                     -48, 57);
    if (settings->time_limit_seconds > 0)
        DrawTrialMenuTime(settings->time_limit_seconds, -48, 75, 0);
    else
        DrawMenuText(TrialMenuCommonLabels[TRIAL_MENU_LABEL_NONE], -48, 75);

    widths[3] = DrawMenuText(TrialMenuMapNames[TRIAL_MAP_OFFICE],
                           MENU_TEXT_MEASURE, MENU_TEXT_MEASURE) + 8;
    widths[4] = 0;
    for (i = 0; i < TRIAL_OBJECTIVE_COUNT; i++) {
        widths[5] = DrawMenuText(TrialMenuObjectiveNames[i], MENU_TEXT_MEASURE, MENU_TEXT_MEASURE) + 8;
        if (widths[4] < widths[5])
            widths[4] = widths[5];
    }
    widths[5] = DrawMenuText(TrialMenuCharacterNames[3], MENU_TEXT_MEASURE, MENU_TEXT_MEASURE) + 8;
    widths[6] = DrawMenuText(
        TrialMenuCommonLabels[TRIAL_MENU_LABEL_STEALTH_OPTIONAL],
        MENU_TEXT_MEASURE, MENU_TEXT_MEASURE) + 8;
    widths[7] = DrawTrialMenuTime(0, MENU_TEXT_MEASURE, MENU_TEXT_MEASURE, 0) + 16;
    if (TrialMenuSettingRow >= TRIAL_SETTING_OBJECTIVE
        || (TrialMenuSettingRow == TRIAL_SETTING_MAP && available_maps > 1)) {
        TrialMenuSettingsLayout[3].flags = MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP;
        TrialMenuSettingsLayout[4].flags = MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP;
        TrialMenuSettingsLayout[3].x = widths[TrialMenuSettingRow] - 44;
        TrialMenuSettingsLayout[3].y = TrialMenuSettingRow * 18 - 54;
        TrialMenuSettingsLayout[4].x = widths[TrialMenuSettingRow] - 28;
        TrialMenuSettingsLayout[4].y = TrialMenuSettingRow * 18 - 55;
    } else {
        TrialMenuSettingsLayout[3].flags = 0;
        TrialMenuSettingsLayout[4].flags = 0;
    }
    DrawTrialMenuImageLayout(layout);
    if (!TrialMenuSettingsChanged)
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_SELECT, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_START_BEGIN);
    else
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_SELECT, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_START_CONFIRM);
    return result;
}
