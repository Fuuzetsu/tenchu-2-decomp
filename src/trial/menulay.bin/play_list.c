#include "trial_menu_overlay.h"
#include "menu_card.h"
#include "audio.h"
#include "pad.h"
#include "file.h"
#include "memory.h"

char *strcpy(char *destination, const char *source);
int sprintf(char *destination, const char *format, ...);

static inline void SetPlayListTextColor(int color)
{
    MenuFontSprite->r = color;
    MenuFontSprite->g = color;
    MenuFontSprite->b = color;
}

int UpdateTrialMissionPlayList(void)
{
    char message[64];
    int result = TRIAL_MENU_PLAY_LIST;
    short waiting = 0;
    GsSPRITE *sprite = GetTrialMenuSprite(7);
    short count, old_selection;
    TrialMenuImageLayout *layout = TrialMenuPlayListLayout;
    TrialMenuMissionSettings *settings;
    TrialEditorMission *mission;
    int i;

    sprite->x = -140;
    sprite->attribute |= 0x40000000;
    /* Retail snapshots the count before changing the initial list. */
    count = TrialMenuMissionCounts[TrialMenuPlayListIndex];
    if (TrialMenuInitializePage) {
        TrialMenuPlayListPhase = TRIAL_PLAY_LIST_SELECT;
        TrialMenuPlayListSelection = 0;
        TrialMenuPlayListFirst = 0;
        TrialMenuPlayListIndex = 1;
        TrialMenuInitializePage = 0;
        TrialMenuSaveListWait = 30;
    }
    if (TrialMenuRefreshPage) {
        TrialMenuRefreshPage = 0;
        TrialMenuPlayListPhase = TRIAL_PLAY_LIST_SELECT;
        TrialMenuSaveListWait = 30;
    }
    if (MenuCardActiveOperation)
        TrialMenuPlayListPhase |= TRIAL_TRANSFER_ACTIVE;
    if (!TrialMenuSaveListWait) {
        if (TrialMenuPlayListIndex >= 2 &&
            (MenuCardFlags[TrialMenuPlayListIndex - 2] & MENU_CARD_REFRESH_PENDING)) {
            waiting = 1;
            goto process_transfers;
        }
    } else {
        TrialMenuSaveListWait--;
        waiting = 1;
        goto process_transfers;
    }
    if (TrialMenuPlayListPhase == TRIAL_PLAY_LIST_SELECT) {
        old_selection = TrialMenuPlayListSelection;
        CheckTrialMenuUnlockCodes();
        if (TrialMenuPressedInput & MENU_BUTTON_CANCEL) {
            PlaySoundEffect(3, 127);
            TrialMenuSwitchPending = 1;
            result = TRIAL_MENU_TITLE;
            TrialMenuTransitionStarted = 1;
        } else if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(2, 127);
            if (count > 0) {
                int list = TrialMenuPlayListIndex;
                int selection = TrialMenuPlayListSelection;
                TrialMenuSelectedList = TrialMenuPlayListIndex;
                TrialMenuSelectedMission = TrialMenuPlayListSelection;
                TrialMenuMissionListTop = TrialMenuPlayListFirst;
                TrialMenuSelectedSettings = &TrialMenuMissionLists[list][selection];
                if (list >= 2) {
                    char *path = TrialMenuCardFileNames
                        [list - 2][selection];
                    unsigned int flags;
                    TrialMenuPlayListPhase = TRIAL_TRANSFER_ACTIVE | TRIAL_TRANSFER_ACCEPT_READ;
                    MenuCardPort = list - 2;
                    MenuCardOperation = MENU_CARD_OP_ACCEPT;
                    flags = MenuCardFlags[list - 2];
                    TrialMenuSelectedPath = path;
                    /* Republish the port before committing the pending flag.
                     * GCC removes one store after allocating its address;
                     * keep both assignments and this read/write ordering. */
                    MenuCardPort = list - 2;
                    MenuCardFlags[list - 2] = flags | MENU_CARD_ACCEPT_PENDING;
                    strcpy(MenuCardFileName, TrialMenuSelectedPath);
                    MenuCardTransferBuffer = &TrialEditorMissionData;
                    MenuCardTransferOffset = 0;
                    MenuCardTransferBytes = MENU_SAVE_BLOCK_BYTES;
                } else {
                    sprintf(TrialMenuMissionPath, TrialMenuPresetPathFormat,
                            TrialMenuPresetDirectory,
                            TrialMenuPresetMissionIndices[selection]);
                    TrialMenuSelectedPath = 0;
                    TrialMenuPlayListPhase = TRIAL_PLAY_LIST_BEGIN_READ;
                    TrialMenuPlayedPreset = TrialMenuPlayListSelection;
                }
            }
        } else if (TrialMenuPressedInput & PAD_DOWN)
            TrialMenuPlayListSelection++;
        else if (TrialMenuPressedInput & PAD_UP)
            TrialMenuPlayListSelection--;
        else if (TrialMenuPressedInput & PAD_RIGHT) {
            TrialMenuPlayListSelection += 4;
            TrialMenuPlayListFirst += 4;
        } else if (TrialMenuPressedInput & PAD_LEFT) {
            TrialMenuPlayListSelection -= 4;
            TrialMenuPlayListFirst -= 4;
        } else if (TrialMenuPressedInput & MENU_BUTTON_R1) {
            PlaySoundEffect(4, 127);
            TrialMenuPlayListSelection = 0;
            TrialMenuPlayListFirst = 0;
            TrialMenuPlayListIndex = TrialMenuPlayListIndex % 3 + 1;
            if (TrialMenuPlayListIndex >= 2) {
                waiting = 1;
                TrialMenuSaveListWait = 30;
                TrialMenuTransitionStarted = 1;
            }
        } else if (TrialMenuPressedInput & MENU_BUTTON_L1) {
            PlaySoundEffect(4, 127);
            TrialMenuPlayListSelection = 0;
            TrialMenuPlayListFirst = 0;
            TrialMenuPlayListIndex = (TrialMenuPlayListIndex + 1) % 3 + 1;
            if (TrialMenuPlayListIndex >= 2) {
                waiting = 1;
                TrialMenuSaveListWait = 30;
                TrialMenuTransitionStarted = 1;
            }
        }
        if (TrialMenuPlayListSelection >= count)
            TrialMenuPlayListSelection = count - 1;
        if (TrialMenuPlayListSelection >= TrialMenuPlayListFirst + 4)
            TrialMenuPlayListFirst++;
        if (TrialMenuPlayListSelection < 0)
            TrialMenuPlayListSelection = 0;
        if (TrialMenuPlayListSelection < TrialMenuPlayListFirst)
            TrialMenuPlayListFirst = TrialMenuPlayListSelection;
        if (TrialMenuPlayListFirst >= count - 4) {
            TrialMenuPlayListFirst = count - 4;
            if (TrialMenuPlayListFirst < 0)
                TrialMenuPlayListFirst = 0;
        }
        if (TrialMenuPlayListFirst < 0)
            TrialMenuPlayListFirst = 0;
        if ((TrialMenuPressedInput & PAD_DIRECTIONS) &&
            TrialMenuPlayListSelection != old_selection)
            PlaySoundEffect(5, 127);
        if (TrialMenuPlayListFirst > 0)
            TrialMenuPlayListLayout[0].flags = MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP;
        if (count - TrialMenuPlayListFirst > 4)
            TrialMenuPlayListLayout[1].flags = MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP;
    } else if (TrialMenuPlayListPhase == TRIAL_PLAY_LIST_BEGIN_READ) {
        DrawTrialCardReading(-1);
        StopXaTrack();
        BeginFileRead(TrialMenuMissionPath);
        TrialMenuPlayListPhase++;
    } else if (TrialMenuPlayListPhase == TRIAL_PLAY_LIST_WAIT_READ) {
        DrawTrialCardActivity();
        DrawTrialCardReading(-1);
        mission = PollFileRead();
        if (mission) {
            TrialEditorMissionData = *mission;
            vfree(mission);
            result = TRIAL_MENU_BRIEFING;
            TrialMenuPlayListPhase = TRIAL_PLAY_LIST_SELECT;
        }
    }
process_transfers:
    if (TrialMenuPlayListPhase & TRIAL_TRANSFER_ACTIVE) {
        if (UpdateTrialMenuCardTransfer((unsigned short *)&TrialMenuPlayListPhase)) {
            TrialMenuPlayListPhase = TRIAL_PLAY_LIST_SELECT;
            result = TRIAL_MENU_BRIEFING;
        }
    }
    if (!(TrialMenuPlayListPhase & TRIAL_TRANSFER_ACTIVE)) {
        if (TrialMenuPlayListIndex >= 2) {
            if (MenuCardFlags[TrialMenuPlayListIndex - 2] & MENU_CARD_MISSING) {
                TrialMenuMissionCounts[TrialMenuPlayListIndex] = -1;
                TrialMenuPlayListPhase = TRIAL_PLAY_LIST_SELECT;
                TrialMenuPlayListSelection = 0;
                TrialMenuCardWasMissing = 1;
            } else if (MenuCardFlags[TrialMenuPlayListIndex - 2] & MENU_CARD_IGNORE_UNFORMATTED) {
                TrialMenuMissionCounts[TrialMenuPlayListIndex] = -2;
                TrialMenuPlayListPhase = TRIAL_PLAY_LIST_SELECT;
                TrialMenuPlayListSelection = 0;
            }
        }
    }
    if (!TrialMenuSwitchPending)
        PollMenuMemoryCard(TrialMenuPlayListIndex - 2);
    count = TrialMenuMissionCounts[TrialMenuPlayListIndex];
    DrawBackground(TrialMenuPageBackground, 2047);
    TrialMenuPlayListLayout[11].x = TrialMenuPlayListIndex * 30 + 20;
    if (TrialMenuPlayListPhase || waiting) {
        DrawTrialMenuImageLayout(layout);
        return result;
    }
    if (TrialMenuMissionCounts[TrialMenuPlayListIndex] > 0 &&
        !(TrialMenuPlayListPhase & TRIAL_TRANSFER_ACTIVE)) {
        TrialMenuPlayListLayout[12].flags = MENU_IMAGE_SPRITE;
        TrialMenuPlayListLayout[12].image = TrialMenuMissionLists
            [TrialMenuPlayListIndex][TrialMenuPlayListSelection].map + 30;
    }
    DrawTrialMenuImageLayout(layout);
    if (count > 0) {
        settings = &TrialMenuMissionLists[TrialMenuPlayListIndex][TrialMenuPlayListSelection];
        SetPlayListTextColor(128);
        DrawTrialMenuTextSpan(settings->title, -120,
                             (TrialMenuPlayListSelection - TrialMenuPlayListFirst) * 18 - 50, 32);
        SetPlayListTextColor(64);
        for (i = 0; i < 4; i++) {
            if (TrialMenuPlayListFirst + i >= count)
                break;
            DrawTrialMenuTextSpan(TrialMenuMissionLists[TrialMenuPlayListIndex]
                [TrialMenuPlayListFirst + i].title, -120, i * 18 - 50, 32);
            if (TrialMenuPlayListIndex == 1 &&
                TrialMenuMissionLists[1][TrialMenuPlayListFirst + i].records[0].time_ticks >= 0) {
                sprite->y = i * 18 - 54;
                DrawSprite(sprite, 1);
            }
        }
        SetPlayListTextColor(0);
        DrawMenuText(TrialMenuObjectiveNames[settings->flags & TRIAL_MISSION_OBJECTIVE_MASK], -90, 26);
        if (settings->flags & TRIAL_MISSION_REQUIRE_STEALTH) {
            sprite = GetTrialMenuSprite(56);
            sprite->x = 98;
            sprite->y = 22;
            DrawSprite(sprite, 1);
        }
        if (settings->time_limit_seconds > 0) {
            sprite = GetTrialMenuSprite(62);
            sprite->x = 70;
            sprite->y = 74;
            DrawSprite(sprite, 1);
            SetPlayListTextColor(128);
            DrawTrialMenuTime(settings->time_limit_seconds, 100, 78, 0);
            SetPlayListTextColor(0);
        }
        DrawTrialMenuTextSpan(settings->author, -90, 44, 16);
        if (settings->records[0].time_ticks >= 0) {
            DrawTrialMenuTextSpan(settings->records[0].name, -90, 62, 8);
            DrawTrialMenuTime(settings->records[0].time_ticks, -22, 62, 1);
            sprite = SliceMenuSpriteVertical(GetTrialMenuSprite(59), 3,
                                            settings->records[0].character);
            sprite->x = 44;
            sprite->y = 58;
            DrawSprite(sprite, 1);
            if (TrialMenuPlayListIndex == 1) {
                sprite = GetTrialMenuSprite(57);
                sprite->x = -120;
                sprite->y = 74;
                DrawSprite(sprite, 1);
                BuildTrialRecordCode(&settings->records[0],
                    TrialMenuPresetMissionIndices[TrialMenuPlayListSelection],
                    TrialMenuPresetCodeSeeds[TrialMenuPresetMissionIndices[TrialMenuPlayListSelection]]);
                DrawTrialRecordCode(TrialMenuRecordCode, -86, 72, 0);
            }
        }
        SetPlayListTextColor(128);
    } else if (count == 0) {
        SetPlayListTextColor(128);
        DrawCenteredTrialMenuText(TrialMenuFileMessages[2], 0, -40, -1);
    } else if (count == -1) {
        SetPlayListTextColor(128);
        sprintf(message, TrialMenuCardMessages[3], TrialMenuDigitNames[TrialMenuPlayListIndex - 1]);
        DrawCenteredTrialMenuText(message, 0, -40, -1);
        if (TrialMenuCardMessages[4]) {
            sprintf(message, TrialMenuCardMessages[4], TrialMenuDigitNames[TrialMenuPlayListIndex - 1]);
            DrawCenteredTrialMenuText(message, 0, -20, -1);
        }
    } else if (count == -2) {
        SetPlayListTextColor(128);
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_UNFORMATTED], 0, -40, -1);
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_UNFORMATTED_DETAIL], 0, -20, -1);
    }
    DrawMenuButtonPrompts(0xa1, 0x22, -1);
    TrialMenuPlayListLayout[0].flags = 0;
    TrialMenuPlayListLayout[1].flags = 0;
    TrialMenuPlayListLayout[12].flags = 0;
    SetPlayListTextColor(128);
    return result;
}
