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
 * List numbers 2/3 address card ports 0/1 in the shared mission cache. */
int UpdateTrialMissionSaveList(short initial_phase)
{
    char message[64];
    TrialMenuMissionSettings *settings;
    /* The directory/row index also receives the confirmation choice. */
    int i, result = TRIAL_MENU_SAVE_LIST;
    int first_prompt, second_prompt;
    short waiting = 0;
    short count, old_selection;
    TrialMenuImageLayout *layout = TrialMenuSaveListLayout;

    if (TrialMenuMissionCounts[TrialMenuSaveListIndex] >= 0 &&
        MenuCardBlocksUsed[TrialMenuSaveListIndex - TRIAL_LIST_CARD_1] < MENU_CARD_USABLE_BLOCKS)
        count = TrialMenuMissionCounts[TrialMenuSaveListIndex] + 1;
    else
        count = TrialMenuMissionCounts[TrialMenuSaveListIndex];
    if ((!TrialMenuSaveListPhase &&
         !(MenuCardFlags[TrialMenuSaveListIndex - TRIAL_LIST_CARD_1] & MENU_CARD_ACCEPT_PENDING) &&
         TrialMenuFileSaveMode) || TrialMenuFileSaveMode >= TRIAL_FILE_SAVE_CANCEL) {
        if (TrialMenuFileSaveMode == TRIAL_FILE_SAVE_NEW) {
            TrialMenuSelectedMission = -1;
            for (i = 0; i < MenuCardDirectoryCounts[TrialMenuSaveListIndex - TRIAL_LIST_CARD_1]; i++) {
                if (!strcmp(TrialMenuMissionPath,
                            TrialMenuCardFileNames[TrialMenuSaveListIndex - TRIAL_LIST_CARD_1][i])) {
                    TrialMenuSelectedMission = i;
                    break;
                }
            }
            TrialMenuFileSaveMode = TRIAL_FILE_SAVE_NONE;
            if (TrialMenuMissionCounts[TrialMenuSaveListIndex] >= 0 &&
                MenuCardBlocksUsed[TrialMenuSaveListIndex - TRIAL_LIST_CARD_1] < MENU_CARD_USABLE_BLOCKS)
                TrialMenuSaveListSelection = TrialMenuSelectedMission + 1;
            else
                TrialMenuSaveListSelection = TrialMenuSelectedMission;
        } else {
            TrialMenuFileSaveMode = TRIAL_FILE_SAVE_NONE;
            result = TRIAL_MENU_RETURN_CALLER;
            TrialMenuSwitchPending = 1;
            MenuCardSkipNextScan = 1;
        }
    }
    if (TrialMenuInitializePage) {
        TrialMenuSaveListPhase = initial_phase;
        TrialMenuSaveListIndex = TrialMenuSelectedList;
        TrialMenuSaveListFirst = TrialMenuMissionListTop;
        if (TrialMenuMissionCounts[TrialMenuSaveListIndex] >= 0 &&
            MenuCardBlocksUsed[TrialMenuSaveListIndex - TRIAL_LIST_CARD_1] < MENU_CARD_USABLE_BLOCKS)
            TrialMenuSaveListSelection = TrialMenuSelectedMission + 1;
        else
            TrialMenuSaveListSelection = TrialMenuSelectedMission;
        if (TrialMenuSaveListIndex < TRIAL_LIST_CARD_1)
            TrialMenuSaveListIndex = TRIAL_LIST_CARD_1;
        TrialMenuInitializePage = 0;
        TrialMenuSaveListWait = 30;
    }
    if (MenuCardActiveOperation)
        TrialMenuSaveListPhase =
            (TrialMenuSaveListPhase | TRIAL_TRANSFER_ACTIVE) & ~TRIAL_TRANSFER_PAGE_MASK;
    if (!TrialMenuSaveListWait) {
        if (TrialMenuSaveListIndex >= TRIAL_LIST_CARD_1 &&
            (MenuCardFlags[TrialMenuSaveListIndex - TRIAL_LIST_CARD_1] & MENU_CARD_REFRESH_PENDING))
            goto wait_for_card;
    } else {
        TrialMenuSaveListWait--;
wait_for_card:
        waiting = 1;
        goto process_transfers;
    }
    if (TrialMenuSaveListPhase == TRIAL_SAVE_LIST_SELECT) {
        if (TrialMenuSaveListIndex == TRIAL_LIST_CARD_1 && (MenuCardFlags[1] & MENU_CARD_IGNORE_UNFORMATTED))
            MenuCardFlags[1] = MENU_CARD_CHECK_AGAIN;
        else if (TrialMenuSaveListIndex == TRIAL_LIST_CARD_2 && (MenuCardFlags[0] & MENU_CARD_IGNORE_UNFORMATTED))
            MenuCardFlags[0] = MENU_CARD_CHECK_AGAIN;
        old_selection = TrialMenuSaveListSelection;
        if (TrialMenuPressedInput & MENU_BUTTON_CANCEL) {
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            TrialMenuSwitchPending = 1;
            result = TRIAL_MENU_RETURN_CALLER;
            MenuCardSkipNextScan = 1;
        } else if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            if (count > 0) {
                if (MenuCardBlocksUsed[TrialMenuSaveListIndex - TRIAL_LIST_CARD_1] < MENU_CARD_USABLE_BLOCKS) {
                    if (TrialMenuSaveListSelection) {
                        TrialMenuSelectedPath = TrialMenuCardFileNames
                            [TrialMenuSaveListIndex - TRIAL_LIST_CARD_1][TrialMenuSaveListSelection - 1];
                        TrialMenuSelectedList = TrialMenuSaveListIndex;
                        TrialMenuSelectedMission = TrialMenuSaveListSelection - 1;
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
                        [TrialMenuSaveListIndex - TRIAL_LIST_CARD_1][TrialMenuSaveListSelection];
                    TrialMenuSelectedMission = TrialMenuSaveListSelection;
                    TrialMenuMissionListTop = TrialMenuSaveListFirst;
                }
                TrialMenuSelectedPort = TrialMenuSaveListIndex - TRIAL_LIST_CARD_1;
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
            TrialMenuSaveListSelection += TRIAL_SAVE_LIST_ROWS;
            TrialMenuSaveListFirst += TRIAL_SAVE_LIST_ROWS;
        } else if (TrialMenuPressedInput & PAD_LEFT) {
            TrialMenuSaveListSelection -= TRIAL_SAVE_LIST_ROWS;
            TrialMenuSaveListFirst -= TRIAL_SAVE_LIST_ROWS;
        } else {
            if (!(TrialMenuPressedInput & MENU_BUTTON_R1)) {
                if (!(TrialMenuPressedInput & MENU_BUTTON_L1))
                    goto clamp_selection;
            }
            PlaySoundEffect(MENU_SOUND_CURSOR, 127);
            TrialMenuSaveListSelection = 0;
            TrialMenuSaveListFirst = 0;
            TrialMenuSaveListIndex =
                (TrialMenuSaveListIndex + 1) % MENU_CARD_PORT_COUNT + TRIAL_LIST_CARD_1;
            if (TrialMenuSaveListIndex >= TRIAL_LIST_CARD_1) {
                waiting = 1;
                TrialMenuSaveListWait = 30;
                MenuCardSkipNextScan = 1;
            }
        }
clamp_selection:
        if (TrialMenuSaveListSelection >= count)
            TrialMenuSaveListSelection = count - 1;
        if (TrialMenuSaveListSelection >= TrialMenuSaveListFirst + TRIAL_SAVE_LIST_ROWS)
            TrialMenuSaveListFirst++;
        if (TrialMenuSaveListSelection < 0)
            TrialMenuSaveListSelection = 0;
        if (TrialMenuSaveListSelection < TrialMenuSaveListFirst)
            TrialMenuSaveListFirst = TrialMenuSaveListSelection;
        /* Keep both original lower-bound checks around the upper clamp. */
        if (TrialMenuSaveListFirst >= count - TRIAL_SAVE_LIST_ROWS) {
            TrialMenuSaveListFirst = count - TRIAL_SAVE_LIST_ROWS;
            if (TrialMenuSaveListFirst < 0)
                TrialMenuSaveListFirst = 0;
        }
        if (TrialMenuSaveListFirst < 0)
            TrialMenuSaveListFirst = 0;
        if ((TrialMenuPressedInput & PAD_DIRECTIONS) && TrialMenuSaveListSelection != old_selection)
            PlaySoundEffect(MENU_SOUND_CURSOR_ALT, 127);
        if (TrialMenuSaveListFirst > 0)
            TrialMenuSaveListLayout[0].flags = MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP;
        if (count - TrialMenuSaveListFirst > TRIAL_SAVE_LIST_ROWS)
            TrialMenuSaveListLayout[1].flags = MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP;
    } else if (TrialMenuSaveListPhase == TRIAL_SAVE_LIST_OVERWRITE) {
        i = UpdateTrialOverwriteConfirmation();
        if (i == TRIAL_DIALOG_ACCEPT) {
            TrialMenuSaveListPhase = TRIAL_TRANSFER_ACTIVE | TRIAL_TRANSFER_ACCEPT_OVERWRITE;
            PrepareTrialMissionTitle();
            InitMenuCardFileHeader(&TrialEditorMissionData.header.card, 0);
            TrialEditorMissionData.checksum = CalculateTrialMissionChecksum(&TrialEditorMissionData);
            MenuCardOperation = MENU_CARD_OP_ACCEPT;
            MenuCardPort = TrialMenuSaveListIndex - TRIAL_LIST_CARD_1;
            MenuCardFlags[TrialMenuSaveListIndex - TRIAL_LIST_CARD_1] |= MENU_CARD_ACCEPT_PENDING;
            strcpy(MenuCardFileName, TrialMenuSelectedPath);
            MenuCardTransferBuffer = &TrialEditorMissionData;
            MenuCardTransferOffset = 0;
            MenuCardTransferBytes = MENU_SAVE_BLOCK_BYTES;
            TrialMenuFileSaveMode = TRIAL_FILE_SAVE_OVERWRITE;
        } else if (i == TRIAL_DIALOG_DECLINE) {
            TrialMenuSaveListPhase = TRIAL_SAVE_LIST_SELECT;
            if (initial_phase)
                TrialMenuFileSaveMode = TRIAL_FILE_SAVE_CANCEL;
        }
    } else if (TrialMenuSaveListPhase == TRIAL_SAVE_LIST_NEW) {
        i = UpdateTrialDefaultConfirmation();
        if (i == TRIAL_DIALOG_ACCEPT) {
            MenuCardOperation = MENU_CARD_OP_ACCEPT;
            TrialMenuSaveListPhase = TRIAL_TRANSFER_ACTIVE | TRIAL_TRANSFER_ACCEPT_NEW;
            MenuCardPort = TrialMenuSaveListIndex - TRIAL_LIST_CARD_1;
            MenuCardFlags[TrialMenuSaveListIndex - TRIAL_LIST_CARD_1] |= MENU_CARD_ACCEPT_PENDING;
            PrepareTrialMissionTitle();
            MakeTrialMissionFileName(TrialMenuMissionPath);
            TrialEditorMissionData.checksum = CalculateTrialMissionChecksum(&TrialEditorMissionData);
            MenuCardPort = TrialMenuSaveListIndex - TRIAL_LIST_CARD_1;
            strcpy(MenuCardFileName, TrialMenuMissionPath);
            MenuCardTransferBuffer = &TrialEditorMissionData;
            MenuCardTransferOffset = 0;
            MenuCardTransferBytes = MENU_SAVE_BLOCK_BYTES;
            TrialMenuFileSaveMode = TRIAL_FILE_SAVE_NEW;
        } else if (i == TRIAL_DIALOG_DECLINE)
            TrialMenuSaveListPhase = TRIAL_SAVE_LIST_SELECT;
    }
process_transfers:
    if (TrialMenuSaveListPhase & TRIAL_TRANSFER_ACTIVE) {
        UpdateTrialFileTransfer((unsigned short *)&TrialMenuSaveListPhase);
        if (TrialMenuSaveListPhase == TRIAL_TRANSFER_ACTIVE)
            TrialMenuSaveListSelection = 0;
    }
    if (!(TrialMenuSaveListPhase & TRIAL_TRANSFER_ACTIVE)) {
        if (TrialMenuSaveListIndex >= TRIAL_LIST_CARD_1) {
            if (MenuCardFlags[TrialMenuSaveListIndex - TRIAL_LIST_CARD_1] & MENU_CARD_MISSING) {
                TrialMenuMissionCounts[TrialMenuSaveListIndex] = TRIAL_LIST_MISSING;
                TrialMenuSaveListPhase = TRIAL_SAVE_LIST_SELECT;
                TrialMenuSaveListSelection = 0;
                TrialMenuConfirmationChoice = MENU_CARD_NO;
            } else if (MenuCardFlags[TrialMenuSaveListIndex - TRIAL_LIST_CARD_1] & MENU_CARD_IGNORE_UNFORMATTED) {
                TrialMenuMissionCounts[TrialMenuSaveListIndex] = TRIAL_LIST_UNFORMATTED;
                TrialMenuSaveListPhase = TRIAL_SAVE_LIST_SELECT;
                TrialMenuSaveListSelection = 0;
            }
        }
    }
    if (!TrialMenuSwitchPending)
        PollMenuMemoryCard(TrialMenuSaveListIndex - TRIAL_LIST_CARD_1);
    if (TrialMenuMissionCounts[TrialMenuSaveListIndex] >= 0 &&
        MenuCardBlocksUsed[TrialMenuSaveListIndex - TRIAL_LIST_CARD_1] < MENU_CARD_USABLE_BLOCKS)
        count = TrialMenuMissionCounts[TrialMenuSaveListIndex] + 1;
    else
        count = TrialMenuMissionCounts[TrialMenuSaveListIndex];
    DrawBackground(TrialMenuPageBackground, 2047);
    TrialMenuSaveListLayout[11].x = TrialMenuSaveListIndex * 30 + 20;
    DrawTrialMenuImageLayout(layout);
    if (TrialMenuSaveListPhase || waiting)
        return result;
    if (count > 0) {
        if (MenuCardBlocksUsed[TrialMenuSaveListIndex - TRIAL_LIST_CARD_1] < MENU_CARD_USABLE_BLOCKS) {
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
                for (i = 0; i < TRIAL_SAVE_LIST_ROWS - 1;) {
                    int next = i + 1;
                    if (TrialMenuSaveListFirst + next >= count)
                        break;
                    DrawTrialMenuTextSpan(TrialMenuMissionLists[TrialMenuSaveListIndex]
                        [TrialMenuSaveListFirst + i].title, -120, i * 18 - 32, 32);
                    i = next;
                }
            } else {
                SetSaveListTextColor(64);
                for (i = 0; i < TRIAL_SAVE_LIST_ROWS; i++) {
                    int mission_row;
                    if (TrialMenuSaveListFirst + i >= count)
                        break;
                    mission_row = i - 1;
                    DrawTrialMenuTextSpan(TrialMenuMissionLists[TrialMenuSaveListIndex]
                        [TrialMenuSaveListFirst + mission_row].title, -120, i * 18 - 50, 32);
                }
            }
            SetSaveListTextColor(128);
        } else {
            /* Retail resets the colour again after selecting the title. */
            SetSaveListTextColor(128);
            settings = &TrialMenuMissionLists[TrialMenuSaveListIndex]
                [TrialMenuSaveListSelection];
            SetSaveListTextColor(128);
            DrawTrialMenuTextSpan(settings->title, -120,
                (TrialMenuSaveListSelection - TrialMenuSaveListFirst) * 18 - 50, 32);
            SetSaveListTextColor(64);
            for (i = 0; i < TRIAL_SAVE_LIST_ROWS; i++) {
                if (TrialMenuSaveListFirst + i >= count)
                    break;
                DrawTrialMenuTextSpan(TrialMenuMissionLists[TrialMenuSaveListIndex]
                    [TrialMenuSaveListFirst + i].title, -120, i * 18 - 50, 32);
            }
            SetSaveListTextColor(128);
        }
        first_prompt = MENU_PROMPT_CIRCLE_CONFIRM;
        second_prompt = MENU_PROMPT_CROSS_CANCEL;
    } else if (count == 0) {
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_NO_SPACE], 0, -40, -1);
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_NO_SPACE_DETAIL], 0, -26, -1);
        first_prompt = MENU_PROMPT_CROSS_CANCEL;
        second_prompt = MENU_PROMPT_NONE;
    } else if (count == TRIAL_LIST_MISSING) {
        sprintf(message, TrialMenuCardMessages[TRIAL_CARD_MESSAGE_INSERT_CARD],
                TrialMenuDigitNames[TrialMenuSaveListIndex - 1]);
        DrawCenteredTrialMenuText(message, 0, -40, -1);
        sprintf(message, TrialMenuCardMessages[TRIAL_CARD_MESSAGE_INSERT_CARD_DETAIL],
                TrialMenuDigitNames[TrialMenuSaveListIndex - 1]);
        DrawCenteredTrialMenuText(message, 0, -20, -1);
        first_prompt = MENU_PROMPT_CROSS_CANCEL;
        second_prompt = MENU_PROMPT_NONE;
    } else if (count == TRIAL_LIST_UNFORMATTED) {
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_UNFORMATTED], 0, -40, -1);
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_UNFORMATTED_DETAIL], 0, -20, -1);
        first_prompt = MENU_PROMPT_CROSS_CANCEL;
        second_prompt = MENU_PROMPT_NONE;
    } else
        /* Other negative counts suppress text and prompts, but clear the arrows. */
        goto clear_arrows;
    DrawMenuButtonPrompts(first_prompt, second_prompt, MENU_PROMPT_NONE);
clear_arrows:
    TrialMenuSaveListLayout[0].flags = 0;
    TrialMenuSaveListLayout[1].flags = 0;
    return result;
}
