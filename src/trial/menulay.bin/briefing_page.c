#include "trial_menu_overlay.h"
#include "menu.h"
#include "pad.h"
#include "audio.h"
#include "save_state.h"
#include "model_draw.h"

int UpdateTrialBriefingPage(int starting_mission)
{
    POLY_F4 panel;
    TrialMenuImageLayout *layout = TrialMenuBriefingLayout;
    GsSPRITE *sprite;
    short y;
    int i, result = TRIAL_MENU_BRIEFING;

    MenuFontSprite->r = 128;
    MenuFontSprite->g = 128;
    MenuFontSprite->b = 128;
    panel.r0 = 0;
    panel.g0 = 0;
    panel.b0 = 0;
    /* Direction input updates the preview even for a forced character.
     * The draw path below restores that character before playing its motion. */
    if (!TrialMenuBriefingInputDisabled) {
        if (TrialMenuPressedInput & MENU_BUTTON_CANCEL) {
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            result = TRIAL_MENU_PLAY_LIST;
        } else if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            TrialMenuSelectedCharacter = TrialMenuBriefingCharacter;
            SaveState->selected_character = TrialMenuBriefingCharacter;
            result = TRIAL_MENU_START_MISSION;
        } else if (TrialMenuPressedInput & PAD_RIGHT) {
            if (!TrialMenuSelectedSettings->character_option)
                PlaySoundEffect(MENU_SOUND_CURSOR, 127);
            if (SaveState->game_flags & GAME_FLAG_TATSUMARU_UNLOCKED) {
                TrialMenuBriefingCharacter = (TrialMenuBriefingCharacter + 1) % 3;
                if (TrialMenuBriefingCharacter == ACTOR_KIND_AYAME && !SaveState->records[ACTOR_KIND_AYAME][0].time_tenths)
                    TrialMenuBriefingCharacter = ACTOR_KIND_TATSUMARU;
            } else {
                TrialMenuBriefingCharacter = (TrialMenuBriefingCharacter + 1) % 2;
                if (TrialMenuBriefingCharacter == ACTOR_KIND_AYAME && !SaveState->records[ACTOR_KIND_AYAME][0].time_tenths)
                    TrialMenuBriefingCharacter = ACTOR_KIND_RIKIMARU;
            }
            UpdateMotion(&TrialMenuPreviewMotions[TrialMenuBriefingCharacter], 0);
        } else if (TrialMenuPressedInput & PAD_LEFT) {
            if (!TrialMenuSelectedSettings->character_option)
                PlaySoundEffect(MENU_SOUND_CURSOR, 127);
            if (SaveState->game_flags & GAME_FLAG_TATSUMARU_UNLOCKED) {
                TrialMenuBriefingCharacter = (TrialMenuBriefingCharacter + 2) % 3;
                if (TrialMenuBriefingCharacter == ACTOR_KIND_AYAME && !SaveState->records[ACTOR_KIND_AYAME][0].time_tenths)
                    TrialMenuBriefingCharacter = ACTOR_KIND_RIKIMARU;
            } else {
                TrialMenuBriefingCharacter = (TrialMenuBriefingCharacter + 1) % 2;
                if (TrialMenuBriefingCharacter == ACTOR_KIND_AYAME && !SaveState->records[ACTOR_KIND_AYAME][0].time_tenths)
                    TrialMenuBriefingCharacter = ACTOR_KIND_RIKIMARU;
            }
            UpdateMotion(&TrialMenuPreviewMotions[TrialMenuBriefingCharacter], 0);
        } else if (TrialMenuPressedInput & MENU_BUTTON_START) {
            if (XaPlaybackState == XA_STOPPED)
                PlayTrialMissionBriefing(TrialMenuSelectedSettings);
        }
    }
    DrawBackground(TrialMenuPageBackground, 2047);
    if (TrialMenuSelectedSettings->character_option) {
        TrialMenuBriefingCharacter = TrialMenuSelectedSettings->character_option - 1;
        TrialMenuBriefingLayout[7].flags = 0;
        TrialMenuBriefingLayout[8].flags = 0;
    } else if ((TrialMenuBriefingCharacter == ACTOR_KIND_TATSUMARU &&
                !(SaveState->game_flags & GAME_FLAG_TATSUMARU_UNLOCKED)) ||
               (TrialMenuBriefingCharacter == ACTOR_KIND_AYAME && !SaveState->records[ACTOR_KIND_AYAME][0].time_tenths)) {
        TrialMenuBriefingCharacter = ACTOR_KIND_RIKIMARU;
    }
    if ((TrialEditorMissionData.header.flags & TRIAL_MISSION_OBJECTIVE_MASK) == TRIAL_OBJECTIVE_ASSASSINATE) {
        TrialMenuBriefingLayout[10].flags = MENU_IMAGE_SPRITE;
        TrialMenuBriefingLayout[10].image = TrialEditorMissionData.header.map + 42;
    } else
        TrialMenuBriefingLayout[10].flags = 0;
    TrialMenuBriefingLayout[0].frame = TrialMenuBriefingCharacter;
    DrawTrialMenuImageLayout(layout);

    setXY4(&panel, -158, -50, 50, -50, -158, 35, 50, 35);
    DrawFlatQuad(&panel, 3, 1);
    setXY4(&panel, -158, 40, 50, 40, -158, 90, 50, 90);
    DrawFlatQuad(&panel, 3, 1);
    PlayMotion(&TrialMenuPreviewMotions[TrialMenuBriefingCharacter], 0);
    UpdateModelPart(&TrialMenuPreviewModels[TrialMenuBriefingCharacter]->root);
    DrawModelInstance(TrialMenuPreviewModels[TrialMenuBriefingCharacter]);

    /* Reuse the row counter for the title width; panel coordinates narrow to shorts. */
    i = (short)DrawMenuText(TrialMenuSelectedSettings->title, MENU_TEXT_MEASURE, 0);
    DrawCenteredTrialMenuText(TrialMenuSelectedSettings->title, 0, -60, 32);
    {
        short left = -i / 2 - 8;
        short right = -i / 2 + (short)(i + 8);
        setXY4(&panel, left, -74, right, -74, left, -54, right, -54);
    }
    DrawFlatQuad(&panel, 3, 1);
    DrawMenuText(TrialMenuObjectiveNames[TrialMenuSelectedSettings->flags & TRIAL_MISSION_OBJECTIVE_MASK],
                 -80, -36);
    if (TrialMenuSelectedSettings->flags & TRIAL_MISSION_REQUIRE_STEALTH) {
        sprite = GetTrialMenuSprite(56);
        sprite->x = -30;
        sprite->y = -38;
        DrawSprite(sprite, 1);
    }
    if (TrialMenuSelectedSettings->time_limit_seconds > 0)
        DrawTrialMenuTime(TrialMenuSelectedSettings->time_limit_seconds, -80, -6, 0);
    else
        DrawMenuText(TrialMenuCommonLabels[TRIAL_MENU_LABEL_NONE], -80, -6);
    DrawTrialMenuTextSpan(TrialMenuSelectedSettings->author, -80, 24, 16);
    for (i = 0; i < 3; i++) {
        y = 54 + i * 15;
        if (TrialMenuSelectedSettings->records[i].time_ticks < 0)
            break;
        DrawTrialMenuTextSpan(TrialMenuSelectedSettings->records[i].name, -128, y, 8);
        DrawTrialMenuTime(TrialMenuSelectedSettings->records[i].time_ticks, -48, y, 1);
    }
    if (!starting_mission)
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_BEGIN, MENU_PROMPT_CROSS_CANCEL, MENU_PROMPT_NONE);
    TrialMenuBriefingLayout[7].flags = MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP;
    TrialMenuBriefingLayout[8].flags = MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP;
    return result;
}
