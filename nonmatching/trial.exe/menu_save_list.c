#include "trial_menu.h"
#include "menu_card.h"
#include "audio.h"
#include "pad.h"

int strcmp(const char *left, const char *right);
char *strcpy(char *destination, const char *source);
int sprintf(char *destination, const char *format, ...);

static inline void SetSaveListTextColor(int color)
{
    MenuFontSprite->r = color;
    MenuFontSprite->g = color;
    MenuFontSprite->b = color;
}

/* Eight visible rows, with a leading new-file row while the card has space.
 * List numbers 2/3 address card ports 0/1 in the shared mission cache.
 * Complete draft: input/clamp branching, scheduling and registers still differ. */
int UpdateTrialMissionSaveList(short initial_phase)
{
    char message[64];
    TrialMenuMissionSettings *settings;
    int i, dialog_result, result = TRIAL_MENU_SAVE_LIST, waiting = 0;
    short count, old_selection;
    TrialMenuImageLayout *layout = TrialMenuSaveListLayout;

    if (TrialMenuMissionCounts[TrialMenuSaveListIndex] >= 0 &&
        MenuCardBlocksUsed[TrialMenuSaveListIndex - 2] < 15)
        count = TrialMenuMissionCounts[TrialMenuSaveListIndex] + 1;
    else
        count = TrialMenuMissionCounts[TrialMenuSaveListIndex];
    if ((!TrialMenuSaveListPhase &&
         !(MenuCardFlags[TrialMenuSaveListIndex - 2] & MENU_CARD_ACCEPT_PENDING) &&
         TrialMenuFileSaveMode) || TrialMenuFileSaveMode >= TRIAL_FILE_SAVE_CANCEL) {
        if (TrialMenuFileSaveMode == TRIAL_FILE_SAVE_NEW) {
            TrialMenuSelectedMission = -1;
            for (i = 0; i < MenuCardDirectoryCounts[TrialMenuSaveListIndex - 2]; i++) {
                if (!strcmp(TrialMenuMissionPath,
                            TrialMenuCardFileNames[TrialMenuSaveListIndex - 2][i])) {
                    TrialMenuSelectedMission = i;
                    break;
                }
            }
            TrialMenuFileSaveMode = TRIAL_FILE_SAVE_NONE;
            if (TrialMenuMissionCounts[TrialMenuSaveListIndex] >= 0 &&
                MenuCardBlocksUsed[TrialMenuSaveListIndex - 2] < 15)
                TrialMenuSaveListSelection = TrialMenuSelectedMission + 1;
            else
                TrialMenuSaveListSelection = TrialMenuSelectedMission;
        } else {
            TrialMenuFileSaveMode = TRIAL_FILE_SAVE_NONE;
            result = TRIAL_MENU_RETURN_CALLER;
            TrialMenuSwitchPending = 1;
            TrialMenuTransitionStarted = 1;
        }
    }
    if (TrialMenuInitializePage) {
        TrialMenuSaveListPhase = initial_phase;
        TrialMenuSaveListIndex = TrialMenuSelectedList;
        TrialMenuSaveListFirst = TrialMenuMissionListTop;
        if (TrialMenuMissionCounts[TrialMenuSaveListIndex] >= 0 &&
            MenuCardBlocksUsed[TrialMenuSaveListIndex - 2] < 15)
            TrialMenuSaveListSelection = TrialMenuSelectedMission + 1;
        else
            TrialMenuSaveListSelection = TrialMenuSelectedMission;
        if (TrialMenuSaveListIndex < 2)
            TrialMenuSaveListIndex = 2;
        TrialMenuInitializePage = 0;
        TrialMenuSaveListWait = 30;
    }
    if (MenuCardActiveOperation)
        TrialMenuSaveListPhase =
            (TrialMenuSaveListPhase | TRIAL_TRANSFER_ACTIVE) & ~TRIAL_TRANSFER_PAGE_MASK;
    if (!TrialMenuSaveListWait) {
        if (TrialMenuSaveListIndex >= 2 &&
            (MenuCardFlags[TrialMenuSaveListIndex - 2] & MENU_CARD_REFRESH_PENDING))
            waiting = 1;
        else if (TrialMenuSaveListPhase == TRIAL_SAVE_LIST_SELECT) {
            if (TrialMenuSaveListIndex == 2 && (MenuCardFlags[1] & MENU_CARD_IGNORE_UNFORMATTED))
                MenuCardFlags[1] = MENU_CARD_CHECK_AGAIN;
            else if (TrialMenuSaveListIndex == 3 && (MenuCardFlags[0] & MENU_CARD_IGNORE_UNFORMATTED))
                MenuCardFlags[0] = MENU_CARD_CHECK_AGAIN;
            old_selection = TrialMenuSaveListSelection;
            if (TrialMenuPressedInput & MENU_BUTTON_CANCEL) {
                PlaySoundEffect(3, 127);
                TrialMenuSwitchPending = 1;
                result = TRIAL_MENU_RETURN_CALLER;
                TrialMenuTransitionStarted = 1;
            } else if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
                PlaySoundEffect(2, 127);
                if (count > 0) {
                    if (MenuCardBlocksUsed[TrialMenuSaveListIndex - 2] < 15) {
                        if (TrialMenuSaveListSelection) {
                            TrialMenuSelectedPath = TrialMenuCardFileNames
                                [TrialMenuSaveListIndex - 2][TrialMenuSaveListSelection - 1];
                            TrialMenuSelectedMission = TrialMenuSaveListSelection - 1;
                            TrialMenuSelectedList = TrialMenuSaveListIndex;
                            TrialMenuSelectedSettings = &TrialMenuMissionLists
                                [TrialMenuSaveListIndex][TrialMenuSaveListSelection - 1];
                            TrialMenuMissionListTop = TrialMenuSaveListFirst - 1;
                        } else {
                            TrialMenuSelectedSettings = 0;
                            TrialMenuSelectedList = TrialMenuSaveListIndex;
                            TrialMenuSelectedMission = TrialMenuSaveListSelection;
                            TrialMenuMissionListTop = TrialMenuSaveListFirst;
                        }
                    } else {
                        TrialMenuSelectedList = TrialMenuSaveListIndex;
                        TrialMenuSelectedSettings = &TrialMenuMissionLists
                            [TrialMenuSaveListIndex][TrialMenuSaveListSelection];
                        TrialMenuSelectedPath = TrialMenuCardFileNames
                            [TrialMenuSaveListIndex - 2][TrialMenuSaveListSelection];
                        TrialMenuSelectedMission = TrialMenuSaveListSelection;
                        TrialMenuMissionListTop = TrialMenuSaveListFirst;
                    }
                    TrialMenuSelectedPort = TrialMenuSaveListIndex - 2;
                    if (TrialMenuSelectedSettings)
                        TrialMenuSaveListPhase = TRIAL_SAVE_LIST_OVERWRITE;
                    else
                        TrialMenuSaveListPhase = TRIAL_SAVE_LIST_NEW;
                }
            } else if (TrialMenuPressedInput & PAD_DOWN)
                TrialMenuSaveListSelection++;
            else if (TrialMenuPressedInput & PAD_UP)
                TrialMenuSaveListSelection--;
            else if (TrialMenuPressedInput & PAD_RIGHT) {
                TrialMenuSaveListSelection += 8;
                TrialMenuSaveListFirst += 8;
            } else if (TrialMenuPressedInput & PAD_LEFT) {
                TrialMenuSaveListSelection -= 8;
                TrialMenuSaveListFirst -= 8;
            } else if ((TrialMenuPressedInput & MENU_BUTTON_R1) || (TrialMenuPressedInput & MENU_BUTTON_L1)) {
                PlaySoundEffect(4, 127);
                TrialMenuSaveListSelection = 0;
                TrialMenuSaveListFirst = 0;
                TrialMenuSaveListIndex = (TrialMenuSaveListIndex + 1) % 2 + 2;
                if (TrialMenuSaveListIndex >= 2) {
                    waiting = 1;
                    TrialMenuSaveListWait = 30;
                    TrialMenuTransitionStarted = 1;
                }
            }
            if (TrialMenuSaveListSelection >= count)
                TrialMenuSaveListSelection = count - 1;
            if (TrialMenuSaveListSelection >= TrialMenuSaveListFirst + 8)
                TrialMenuSaveListFirst++;
            if (TrialMenuSaveListSelection < 0)
                TrialMenuSaveListSelection = 0;
            if (TrialMenuSaveListSelection < TrialMenuSaveListFirst)
                TrialMenuSaveListFirst = TrialMenuSaveListSelection;
            /* Keep both original lower-bound checks around the upper clamp. */
            if (TrialMenuSaveListFirst >= count - 8) {
                TrialMenuSaveListFirst = count - 8;
                if (TrialMenuSaveListFirst < 0)
                    TrialMenuSaveListFirst = 0;
            }
            if (TrialMenuSaveListFirst < 0)
                TrialMenuSaveListFirst = 0;
            if ((TrialMenuPressedInput & PAD_DIRECTIONS) && TrialMenuSaveListSelection != old_selection)
                PlaySoundEffect(5, 127);
            if (TrialMenuSaveListFirst > 0)
                TrialMenuSaveListLayout[0].flags = MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP;
            if (count - TrialMenuSaveListFirst > 8)
                TrialMenuSaveListLayout[1].flags = MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP;
        } else if (TrialMenuSaveListPhase == TRIAL_SAVE_LIST_OVERWRITE) {
            dialog_result = UpdateTrialOverwriteConfirmation();
            if (dialog_result == TRIAL_DIALOG_ACCEPT) {
                TrialMenuSaveListPhase = TRIAL_TRANSFER_ACTIVE | TRIAL_TRANSFER_ACCEPT_OVERWRITE;
                PrepareTrialMissionTitle();
                InitMenuCardFileHeader(&TrialEditorMissionData.header.card, 0);
                TrialEditorMissionData.checksum = CalculateTrialMissionChecksum(&TrialEditorMissionData);
                MenuCardOperation = MENU_CARD_OP_ACCEPT;
                MenuCardPort = TrialMenuSaveListIndex - 2;
                MenuCardFlags[TrialMenuSaveListIndex - 2] |= MENU_CARD_ACCEPT_PENDING;
                strcpy(MenuCardFileName, TrialMenuSelectedPath);
                MenuCardTransferBuffer = &TrialEditorMissionData;
                MenuCardTransferOffset = 0;
                MenuCardTransferBytes = MENU_SAVE_BLOCK_BYTES;
                TrialMenuFileSaveMode = TRIAL_FILE_SAVE_OVERWRITE;
            } else if (dialog_result == TRIAL_DIALOG_DECLINE) {
                TrialMenuSaveListPhase = TRIAL_SAVE_LIST_SELECT;
                if (initial_phase)
                    TrialMenuFileSaveMode = TRIAL_FILE_SAVE_CANCEL;
            }
        } else if (TrialMenuSaveListPhase == TRIAL_SAVE_LIST_NEW) {
            dialog_result = UpdateTrialDefaultConfirmation();
            if (dialog_result == TRIAL_DIALOG_ACCEPT) {
                MenuCardOperation = MENU_CARD_OP_ACCEPT;
                TrialMenuSaveListPhase = TRIAL_TRANSFER_ACTIVE | TRIAL_TRANSFER_ACCEPT_NEW;
                MenuCardPort = TrialMenuSaveListIndex - 2;
                MenuCardFlags[TrialMenuSaveListIndex - 2] |= MENU_CARD_ACCEPT_PENDING;
                PrepareTrialMissionTitle();
                MakeTrialMissionFileName(TrialMenuMissionPath);
                TrialEditorMissionData.checksum = CalculateTrialMissionChecksum(&TrialEditorMissionData);
                MenuCardPort = TrialMenuSaveListIndex - 2;
                strcpy(MenuCardFileName, TrialMenuMissionPath);
                MenuCardTransferBuffer = &TrialEditorMissionData;
                MenuCardTransferOffset = 0;
                MenuCardTransferBytes = MENU_SAVE_BLOCK_BYTES;
                TrialMenuFileSaveMode = TRIAL_FILE_SAVE_NEW;
            } else if (dialog_result == TRIAL_DIALOG_DECLINE)
                TrialMenuSaveListPhase = TRIAL_SAVE_LIST_SELECT;
        }
    } else {
        TrialMenuSaveListWait--;
        waiting = 1;
    }
    if (TrialMenuSaveListPhase & TRIAL_TRANSFER_ACTIVE) {
        UpdateTrialFileTransfer((unsigned short *)&TrialMenuSaveListPhase);
        if (TrialMenuSaveListPhase == TRIAL_TRANSFER_ACTIVE)
            TrialMenuSaveListSelection = 0;
    }
    if (!(TrialMenuSaveListPhase & TRIAL_TRANSFER_ACTIVE)) {
        if (TrialMenuSaveListIndex >= 2) {
            if (MenuCardFlags[TrialMenuSaveListIndex - 2] & MENU_CARD_MISSING) {
                TrialMenuMissionCounts[TrialMenuSaveListIndex] = -1;
                TrialMenuSaveListPhase = TRIAL_SAVE_LIST_SELECT;
                TrialMenuSaveListSelection = 0;
                TrialMenuCardWasMissing = 1;
            } else if (MenuCardFlags[TrialMenuSaveListIndex - 2] & MENU_CARD_IGNORE_UNFORMATTED) {
                TrialMenuMissionCounts[TrialMenuSaveListIndex] = -2;
                TrialMenuSaveListPhase = TRIAL_SAVE_LIST_SELECT;
                TrialMenuSaveListSelection = 0;
            }
        }
    }
    if (!TrialMenuSwitchPending)
        PollMenuMemoryCard(TrialMenuSaveListIndex - 2);
    if (TrialMenuMissionCounts[TrialMenuSaveListIndex] >= 0 &&
        MenuCardBlocksUsed[TrialMenuSaveListIndex - 2] < 15)
        count = TrialMenuMissionCounts[TrialMenuSaveListIndex] + 1;
    else
        count = TrialMenuMissionCounts[TrialMenuSaveListIndex];
    DrawBackground(TrialMenuPageBackground, 2047);
    TrialMenuSaveListLayout[11].x = TrialMenuSaveListIndex * 30 + 20;
    DrawTrialMenuImageLayout(layout);
    if (!TrialMenuSaveListPhase && !waiting) {
        if (count > 0) {
            if (MenuCardBlocksUsed[TrialMenuSaveListIndex - 2] < 15) {
                SetSaveListTextColor(128);
                if (!TrialMenuSaveListSelection)
                    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_NEW_FILE], 0, -50, -1);
                else {
                    settings = &TrialMenuMissionLists[TrialMenuSaveListIndex]
                        [TrialMenuSaveListSelection - 1];
                    DrawTrialMenuTextSpan(settings->title, -120,
                        (TrialMenuSaveListSelection - TrialMenuSaveListFirst) * 18 - 50, 32);
                }
                if (!TrialMenuSaveListFirst) {
                    SetSaveListTextColor(64);
                    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_NEW_FILE], 0, -50, -1);
                    for (i = 0; i < 7;) {
                        int next = i + 1;
                        if (TrialMenuSaveListFirst + next >= count)
                            break;
                        DrawTrialMenuTextSpan(TrialMenuMissionLists[TrialMenuSaveListIndex]
                            [TrialMenuSaveListFirst + i].title, -120, i * 18 - 32, 32);
                        i = next;
                    }
                } else {
                    SetSaveListTextColor(64);
                    for (i = 0; i < 8; i++) {
                        if (TrialMenuSaveListFirst + i >= count)
                            break;
                        DrawTrialMenuTextSpan(TrialMenuMissionLists[TrialMenuSaveListIndex]
                            [TrialMenuSaveListFirst + (i - 1)].title, -120, i * 18 - 50, 32);
                    }
                }
            } else {
                /* Retail resets the colour again after selecting the title. */
                SetSaveListTextColor(128);
                settings = &TrialMenuMissionLists[TrialMenuSaveListIndex]
                    [TrialMenuSaveListSelection];
                SetSaveListTextColor(128);
                DrawTrialMenuTextSpan(settings->title, -120,
                    (TrialMenuSaveListSelection - TrialMenuSaveListFirst) * 18 - 50, 32);
                SetSaveListTextColor(64);
                for (i = 0; i < 8; i++) {
                    if (TrialMenuSaveListFirst + i >= count)
                        break;
                    DrawTrialMenuTextSpan(TrialMenuMissionLists[TrialMenuSaveListIndex]
                        [TrialMenuSaveListFirst + i].title, -120, i * 18 - 50, 32);
                }
            }
            SetSaveListTextColor(128);
            DrawMenuButtonPrompts(0xa1, 0x22, -1);
        } else if (count == 0) {
            DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_NO_SPACE], 0, -40, -1);
            DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_NO_SPACE_DETAIL], 0, -26, -1);
            DrawMenuButtonPrompts(0x22, -1, -1);
        } else if (count == -1) {
            sprintf(message, TrialMenuCardMessages[TRIAL_CARD_MESSAGE_INSERT_CARD],
                    TrialMenuDigitNames[TrialMenuSaveListIndex - 1]);
            DrawCenteredTrialMenuText(message, 0, -40, -1);
            sprintf(message, TrialMenuCardMessages[TRIAL_CARD_MESSAGE_INSERT_CARD_DETAIL],
                    TrialMenuDigitNames[TrialMenuSaveListIndex - 1]);
            DrawCenteredTrialMenuText(message, 0, -20, -1);
            DrawMenuButtonPrompts(0x22, -1, -1);
        } else if (count == -2) {
            DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_UNFORMATTED], 0, -40, -1);
            DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_UNFORMATTED_DETAIL], 0, -20, -1);
            DrawMenuButtonPrompts(0x22, -1, -1);
        } else
            return result;
        TrialMenuSaveListLayout[0].flags = 0;
        TrialMenuSaveListLayout[1].flags = 0;
    }
    return result;
}
