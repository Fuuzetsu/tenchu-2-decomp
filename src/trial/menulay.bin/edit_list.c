#include "trial_menu_overlay.h"
#include "menu_card.h"
#include "audio.h"
#include "pad.h"

char *strcpy(char *destination, const char *source);
int strncmp(const char *first, const char *second, unsigned int bytes);
int sprintf(char *destination, const char *format, ...);

static inline void SetEditListTextColor(int color)
{
    MenuFontSprite->r = color;
    MenuFontSprite->g = color;
    MenuFontSprite->b = color;
}

static inline void SetEditMissionReadBuffer(void)
{
    strcpy(MenuCardFileName, TrialMenuSelectedPath);
    MenuCardTransferBuffer = &TrialEditorMissionData;
    MenuCardTransferOffset = 0;
    MenuCardTransferBytes = MENU_SAVE_BLOCK_BYTES;
}

int UpdateTrialMissionEditList(void)
{
    char message[64];
    int result = TRIAL_MENU_EDIT_LIST;
    int deleting = 0;
    short waiting = 0;
    GsSPRITE *sprite = GetTrialMenuSprite(7);
    short count, old_selection;
    TrialMenuImageLayout *layout = TrialMenuEditListLayout;
    TrialMenuMissionSettings *settings;
    int choice, port;

    sprite->x = -140;
    sprite->attribute |= 0x40000000;
    /* The count is read before initialization selects the working mission. */
    count = TrialMenuMissionCounts[TrialMenuEditListIndex];
    if (TrialMenuInitializePage) {
        TrialMenuEditListPhase = TRIAL_EDIT_LIST_SELECT;
        TrialMenuEditListSelection = 0;
        TrialMenuEditListFirst = 0;
        TrialMenuEditListIndex = 0;
        TrialMenuInitializePage = 0;
        TrialMenuSaveListWait = 30;
    }
    if (MenuCardActiveOperation)
        TrialMenuEditListPhase |= TRIAL_TRANSFER_ACTIVE;
    if (!TrialMenuSaveListWait) {
        if (TrialMenuEditListIndex >= 2 &&
            (MenuCardFlags[TrialMenuEditListIndex - 2] & MENU_CARD_REFRESH_PENDING)) {
            waiting = 1;
            goto process_transfers;
        }
    } else {
        TrialMenuSaveListWait--;
        waiting = 1;
        goto process_transfers;
    }
    if (TrialMenuEditListPhase == TRIAL_EDIT_LIST_SELECT) {
        old_selection = TrialMenuEditListSelection;
        CheckTrialMenuUnlockCodes();
        if (TrialMenuPressedInput & MENU_BUTTON_CANCEL) {
            PlaySoundEffect(3, 127);
            TrialMenuSwitchPending = 1;
            result = TRIAL_MENU_TITLE;
            TrialMenuTransitionStarted = 1;
        } else if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            if (TrialMenuEditListIndex == 1 &&
                TrialMenuMissionLists[1][TrialMenuEditListSelection].records[0].time_ticks < 0)
                PlaySoundEffect(3, 127);
            else if (count > 0) {
                PlaySoundEffect(2, 127);
                TrialMenuSelectedSettings = &TrialMenuMissionLists
                    [TrialMenuEditListIndex][TrialMenuEditListSelection];
                TrialMenuWorkingSettings = *TrialMenuSelectedSettings;
                TrialMenuEditListPhase = TRIAL_EDIT_LIST_ACTION;
                TrialMenuSettingsChanged = 1;
                TrialMenuSelectedList = TrialMenuEditListIndex;
                TrialMenuSelectedMission = TrialMenuEditListSelection;
                TrialMenuMissionListTop = TrialMenuEditListFirst;
                if (TrialMenuEditListIndex == 1) {
                    sprintf(TrialMenuMissionPath, TrialMenuPresetPathFormat,
                            TrialMenuPresetDirectory,
                            TrialMenuPresetMissionIndices[TrialMenuEditListSelection]);
                    TrialMenuSelectedPath = 0;
                    TrialMenuEditListPhase = TRIAL_EDIT_LIST_COPY_PORT;
                } else if (TrialMenuEditListIndex >= 2) {
                    TrialMenuSelectedPort = TrialMenuEditListIndex - 2;
                    MenuCardPort = TrialMenuSelectedPort;
                    TrialMenuSelectedPath = TrialMenuCardFileNames
                        [TrialMenuEditListIndex - 2][TrialMenuEditListSelection];
                }
            } else if (TrialMenuEditListIndex == 0) {
                PlaySoundEffect(2, 127);
                ResetTrialMissionData();
                ResetTrialMenuSettings(&TrialMenuWorkingSettings);
                TrialMenuSelectedSettings = 0;
                TrialMissionSettingsData.flags = -1;
                TrialMenuSelectedList = 0;
                TrialMenuSelectedMission = -1;
                TrialMenuMissionListTop = 0;
                result = TRIAL_MENU_MISSION_SETTINGS;
                TrialMenuSettingsChanged = 0;
            } else
                PlaySoundEffect(3, 127);
        } else if (TrialMenuPressedInput & PAD_DOWN)
            TrialMenuEditListSelection++;
        else if (TrialMenuPressedInput & PAD_UP)
            TrialMenuEditListSelection--;
        else if (TrialMenuPressedInput & PAD_RIGHT) {
            TrialMenuEditListSelection += 4;
            TrialMenuEditListFirst += 4;
        } else if (TrialMenuPressedInput & PAD_LEFT) {
            TrialMenuEditListSelection -= 4;
            TrialMenuEditListFirst -= 4;
        } else if (TrialMenuPressedInput & MENU_BUTTON_R1) {
            TrialMenuCopyDestinationPort = -1;
            PlaySoundEffect(4, 127);
            TrialMenuEditListSelection = 0;
            TrialMenuEditListFirst = 0;
            TrialMenuEditListIndex = (TrialMenuEditListIndex + 1) % 4;
            if (!TrialMenuPresetEditingEnabled && TrialMenuEditListIndex == 1)
                TrialMenuEditListIndex = 2;
            if (TrialMenuEditListIndex >= 2) {
                waiting = 1;
                TrialMenuSaveListWait = 30;
                TrialMenuTransitionStarted = 1;
            }
        } else if (TrialMenuPressedInput & MENU_BUTTON_L1) {
            TrialMenuCopyDestinationPort = -1;
            PlaySoundEffect(4, 127);
            TrialMenuEditListSelection = 0;
            TrialMenuEditListFirst = 0;
            TrialMenuEditListIndex = (TrialMenuEditListIndex + 3) % 4;
            if (!TrialMenuPresetEditingEnabled && TrialMenuEditListIndex == 1)
                TrialMenuEditListIndex = 0;
            if (TrialMenuEditListIndex >= 2) {
                waiting = 1;
                TrialMenuSaveListWait = 30;
                TrialMenuTransitionStarted = 1;
            }
        }
        if (TrialMenuEditListSelection >= count)
            TrialMenuEditListSelection = count - 1;
        if (TrialMenuEditListSelection >= TrialMenuEditListFirst + 4)
            TrialMenuEditListFirst++;
        if (TrialMenuEditListSelection < 0)
            TrialMenuEditListSelection = 0;
        if (TrialMenuEditListSelection < TrialMenuEditListFirst)
            TrialMenuEditListFirst = TrialMenuEditListSelection;
        if (TrialMenuEditListFirst >= count - 4) {
            TrialMenuEditListFirst = count - 4;
            if (TrialMenuEditListFirst < 0)
                TrialMenuEditListFirst = 0;
        }
        if (TrialMenuEditListFirst < 0)
            TrialMenuEditListFirst = 0;
        if ((TrialMenuPressedInput & PAD_DIRECTIONS) &&
            TrialMenuEditListSelection != old_selection)
            PlaySoundEffect(5, 127);
        if (TrialMenuEditListFirst > 0)
            TrialMenuEditListLayout[0].flags = MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP;
        if (count - TrialMenuEditListFirst > 4)
            TrialMenuEditListLayout[1].flags = MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP;
    } else if (TrialMenuEditListPhase == TRIAL_EDIT_LIST_ACTION) {
        choice = UpdateTrialFileActionMenu();
        if (choice == TRIAL_FILE_ACTION_EDIT) {
            if (!TrialMenuSelectedSettings->password[0]) {
                TrialMenuEditListPhase = TRIAL_TRANSFER_ACTIVE | TRIAL_TRANSFER_ACCEPT_READ;
                MenuCardPort = TrialMenuEditListIndex - 2;
                MenuCardOperation = MENU_CARD_OP_ACCEPT;
                MenuCardFlags[TrialMenuEditListIndex - 2] |= MENU_CARD_ACCEPT_PENDING;
                SetEditMissionReadBuffer();
            } else {
                TrialMenuEditListPhase = TRIAL_EDIT_LIST_PASSWORD;
                FillTrialMenuSpaces(TrialMenuName, 64);
                TrialMenuNameSprite = *GetTrialMenuSprite(24);
                TrialMenuNameSprite.x = 0;
                TrialMenuNameSprite.y = -88;
                TrialMenuNameLength = 8;
                TrialMenuNameSprite.attribute |= 0x40000000;
                result = TRIAL_MENU_NAME_ENTRY;
            }
        } else if (choice == TRIAL_FILE_ACTION_DELETE)
            TrialMenuEditListPhase = choice;
        else if (choice == TRIAL_FILE_ACTION_COPY)
            TrialMenuEditListPhase = choice;
        else if (choice == TRIAL_FILE_ACTION_CANCEL)
            TrialMenuEditListPhase = TRIAL_EDIT_LIST_SELECT;
    } else if (TrialMenuEditListPhase == TRIAL_EDIT_LIST_COPY_PORT) {
        choice = UpdateTrialCopyPortMenu();
        if (choice == 1) {
            TrialMenuEditListPhase = TRIAL_TRANSFER_ACTIVE | TRIAL_TRANSFER_COPY_ACCEPT_SOURCE;
            if (TrialMenuEditListIndex >= 2) {
                unsigned int flags;
                MenuCardPort = TrialMenuEditListIndex - 2;
                flags = MenuCardFlags[TrialMenuEditListIndex - 2];
                MenuCardOperation = MENU_CARD_OP_ACCEPT;
                /* Keep the port selection and its publication around the
                 * request setup; one store disappears after allocation. */
                MenuCardPort = TrialMenuEditListIndex - 2;
                MenuCardFlags[TrialMenuEditListIndex - 2] = flags | MENU_CARD_ACCEPT_PENDING;
                SetEditMissionReadBuffer();
            }
            TrialMenuCopyDestinationPort = 0;
            TrialMenuCopySourcePort = TrialMenuEditListIndex - 2;
        } else if (choice == 2) {
            TrialMenuEditListPhase = TRIAL_TRANSFER_ACTIVE | TRIAL_TRANSFER_COPY_ACCEPT_SOURCE;
            if (TrialMenuEditListIndex >= 2) {
                unsigned int flags;
                MenuCardPort = TrialMenuEditListIndex - 2;
                flags = MenuCardFlags[TrialMenuEditListIndex - 2];
                MenuCardOperation = MENU_CARD_OP_ACCEPT;
                MenuCardPort = TrialMenuEditListIndex - 2;
                MenuCardFlags[TrialMenuEditListIndex - 2] = flags | MENU_CARD_ACCEPT_PENDING;
                SetEditMissionReadBuffer();
            }
            TrialMenuCopyDestinationPort = 1;
            TrialMenuCopySourcePort = TrialMenuEditListIndex - 2;
        } else if (choice == 3)
            TrialMenuEditListPhase = TRIAL_EDIT_LIST_SELECT;
    } else if (TrialMenuEditListPhase == TRIAL_EDIT_LIST_DELETE) {
        choice = UpdateTrialDeleteMenu();
        if (choice == TRIAL_DIALOG_ACCEPT) {
            UpdateTrialMissionCache(TRIAL_CACHE_REMOVE,
                                    TrialMenuEditListIndex - 2, TrialMenuEditListSelection);
            TrialMenuEditListSelection = 0;
            TrialMenuEditListPhase = TRIAL_EDIT_LIST_SELECT;
        } else if (choice == TRIAL_DIALOG_DECLINE)
            TrialMenuEditListPhase = TRIAL_EDIT_LIST_SELECT;
        deleting = 1;
    } else if (TrialMenuEditListPhase == TRIAL_EDIT_LIST_PASSWORD) {
        if (TrialMenuNameAccepted) {
            TrialMenuNameAccepted = 0;
            if (!strncmp(TrialMenuName, TrialMenuSelectedSettings->password, 8)) {
                TrialMenuEditListPhase = TRIAL_TRANSFER_ACTIVE | TRIAL_TRANSFER_ACCEPT_READ;
                MenuCardOperation = MENU_CARD_OP_ACCEPT;
                MenuCardPort = TrialMenuEditListIndex - 2;
                MenuCardFlags[TrialMenuEditListIndex - 2] |= MENU_CARD_ACCEPT_PENDING;
                SetEditMissionReadBuffer();
            } else
                TrialMenuEditListPhase = TRIAL_EDIT_LIST_SELECT;
        } else
            UpdateTrialFileActionMenu();
    }
process_transfers:
    if (TrialMenuEditListPhase & TRIAL_TRANSFER_ACTIVE) {
        if (UpdateTrialMenuCardTransfer((unsigned short *)&TrialMenuEditListPhase)) {
            TrialMenuEditListPhase = TRIAL_EDIT_LIST_SELECT;
            result = TRIAL_MENU_EDIT_SELECTED_MISSION;
        }
    }
    if (!(TrialMenuEditListPhase & TRIAL_TRANSFER_ACTIVE)) {
        if (TrialMenuEditListIndex >= 2) {
            if (MenuCardFlags[TrialMenuEditListIndex - 2] & MENU_CARD_MISSING) {
                TrialMenuMissionCounts[TrialMenuEditListIndex] = -1;
                TrialMenuEditListSelection = 0;
                TrialMenuEditListPhase = TRIAL_EDIT_LIST_SELECT;
                TrialMenuCardWasMissing = 1;
            } else if (MenuCardFlags[TrialMenuEditListIndex - 2] & MENU_CARD_IGNORE_UNFORMATTED) {
                TrialMenuMissionCounts[TrialMenuEditListIndex] = -2;
                TrialMenuEditListPhase = TRIAL_EDIT_LIST_SELECT;
                TrialMenuEditListSelection = 0;
            }
        }
    }
    if (TrialMenuCopyDestinationPort >= 0 && !TrialMenuSwitchPending)
        PollMenuMemoryCard(TrialMenuCopyDestinationPort);
    else if (TrialMenuEditListIndex < 2 && !TrialMenuSwitchPending) {
        if (MenuCardFlags[0] & (MENU_CARD_READ_PENDING | MENU_CARD_WRITE_PENDING))
            port = 0;
        else if (MenuCardFlags[1] & (MENU_CARD_READ_PENDING | MENU_CARD_WRITE_PENDING))
            port = 1;
        else
            port = -1;
        PollMenuMemoryCard(port);
    }
    if (TrialMenuEditListIndex >= 2 && !TrialMenuSwitchPending)
        PollMenuMemoryCard(TrialMenuEditListIndex - 2);
    count = TrialMenuMissionCounts[TrialMenuEditListIndex];
    DrawBackground(TrialMenuPageBackground, 2047);
    TrialMenuEditListLayout[12].x = TrialMenuEditListIndex * 30 + 20;
    if ((TrialMenuEditListPhase & TRIAL_TRANSFER_ACTIVE) || deleting || waiting) {
        DrawTrialMenuImageLayout(layout);
        return result;
    }
    if (TrialMenuMissionCounts[TrialMenuEditListIndex] > 0) {
        TrialMenuEditListLayout[13].flags = MENU_IMAGE_SPRITE;
        TrialMenuEditListLayout[13].image = TrialMenuMissionLists
            [TrialMenuEditListIndex][TrialMenuEditListSelection].map + 30;
    }
    if (TrialMenuPresetEditingEnabled)
        TrialMenuEditListLayout[6].flags = MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP;
    else
        TrialMenuEditListLayout[6].flags = 0;
    DrawTrialMenuImageLayout(layout);
    if (count > 0) {
        settings = &TrialMenuMissionLists[TrialMenuEditListIndex][TrialMenuEditListSelection];
        if (TrialMenuEditListIndex == 1) {
            /* Both completed and locked selections use full intensity.
             * This redundant split preserves the original late-merged layout.
             * HUMANISATION: the erased predicate is not recoverable from the
             * final instructions; replace this reconstruction when a direct
             * source form preserves the same bytes. */
            if (settings->records[0].time_ticks >= 0)
                SetEditListTextColor(128);
            else
                SetEditListTextColor(128);
            DrawTrialMenuTextSpan(settings->title, -120,
                                 (TrialMenuEditListSelection - TrialMenuEditListFirst) * 18 - 50, 32);
            for (choice = 0; choice < 4; choice++) {
                if (TrialMenuEditListFirst + choice >= count)
                    break;
                if (TrialMenuMissionLists[TrialMenuEditListIndex]
                        [TrialMenuEditListFirst + choice].records[0].time_ticks >= 0) {
                    (MenuFontSprite->r = 64, MenuFontSprite->g = 64, MenuFontSprite->b = 64);
                    sprite->y = choice * 18 - 54;
                    DrawSprite(sprite, 1);
                } else
                    (MenuFontSprite->r = 64, MenuFontSprite->g = 64, MenuFontSprite->b = 64);
                DrawTrialMenuTextSpan(TrialMenuMissionLists[TrialMenuEditListIndex]
                    [TrialMenuEditListFirst + choice].title, -120, choice * 18 - 50, 32);
            }
            SetEditListTextColor(128);
        } else {
            SetEditListTextColor(128);
            DrawTrialMenuTextSpan(settings->title, -120,
                                 (TrialMenuEditListSelection - TrialMenuEditListFirst) * 18 - 50, 32);
            SetEditListTextColor(64);
            for (choice = 0; choice < 4; choice++) {
                if (TrialMenuEditListFirst + choice >= count)
                    break;
                DrawTrialMenuTextSpan(TrialMenuMissionLists[TrialMenuEditListIndex]
                    [TrialMenuEditListFirst + choice].title, -120, choice * 18 - 50, 32);
            }
        }
        SetEditListTextColor(0);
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
            SetEditListTextColor(128);
            DrawTrialMenuTime(settings->time_limit_seconds, 100, 78, 0);
            SetEditListTextColor(0);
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
            if (TrialMenuEditListIndex == 1) {
                sprite = GetTrialMenuSprite(57);
                sprite->x = -120;
                sprite->y = 74;
                DrawSprite(sprite, 1);
                BuildTrialRecordCode(&settings->records[0],
                    TrialMenuPresetMissionIndices[TrialMenuEditListSelection],
                    TrialMenuPresetCodeSeeds[TrialMenuPresetMissionIndices[TrialMenuEditListSelection]]);
                DrawTrialRecordCode(TrialMenuRecordCode, -86, 72, 0);
            }
        }
        SetEditListTextColor(128);
    } else if (count == 0) {
        SetEditListTextColor(128);
        if (TrialMenuEditListIndex == 0)
            DrawCenteredTrialMenuText(TrialMenuFileMessages[0], 0, -40, -1);
        else
            DrawCenteredTrialMenuText(TrialMenuFileMessages[2], 0, -40, -1);
    } else if (count == -1) {
        SetEditListTextColor(128);
        sprintf(message, TrialMenuCardMessages[3], TrialMenuDigitNames[TrialMenuEditListIndex - 1]);
        DrawCenteredTrialMenuText(message, 0, -40, -1);
        if (TrialMenuCardMessages[4]) {
            sprintf(message, TrialMenuCardMessages[4], TrialMenuDigitNames[TrialMenuEditListIndex - 1]);
            DrawCenteredTrialMenuText(message, 0, -20, -1);
        }
    } else if (count == -2) {
        SetEditListTextColor(128);
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_UNFORMATTED], 0, -40, -1);
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_UNFORMATTED_DETAIL], 0, -20, -1);
    }
    DrawMenuButtonPrompts(0xa1, 0x22, -1);
    TrialMenuEditListLayout[0].flags = 0;
    TrialMenuEditListLayout[1].flags = 0;
    TrialMenuEditListLayout[2].flags = 0;
    TrialMenuEditListLayout[13].flags = 0;
    return result;
}
