#include "trial_menu_overlay.h"
#include "menu_card.h"
#include "audio.h"
#include "pad.h"
#include "file.h"
#include "memory.h"

char *strcpy(char *destination, const char *source);
char *strncpy(char *destination, const char *source, unsigned int count);
int strncmp(const char *left, const char *right, unsigned int count);

/* Keep the destination for the acknowledgement after returning polling to the
 * source card. Negative sources identify the working mission or a disc preset. */
static inline void FinishTrialMissionCopy(void)
{
    if (TrialMenuCopyDestinationPort >= 0) {
        TrialMenuCopyNoticePort = TrialMenuCopyDestinationPort;
        MenuCardFlags[TrialMenuCopyDestinationPort] |= MENU_CARD_CHECK_AGAIN;
        if (TrialMenuCopySourcePort >= 0)
            MenuCardLastPort = TrialMenuCopySourcePort;
        TrialMenuCopyDestinationPort = -1;
    }
}

/* The low nibble retains the caller's list page. Only a successful full mission
 * read returns one; directory refreshes, saves and copies finish on that page. */
int UpdateTrialMenuCardTransfer(unsigned short *state)
{
    int loaded = 0;
    int phase = *state & TRIAL_TRANSFER_PHASE_MASK;
    unsigned short page = *state & TRIAL_TRANSFER_PAGE_MASK;
    int choice;
    TrialEditorMission *mission;

    if (!phase)
        phase = TRIAL_TRANSFER_CHECK_DIRECTORY;
    MenuFontSprite->r = 0;
    MenuFontSprite->g = 0;
    MenuFontSprite->b = 0;
    switch (phase) {
    case TRIAL_TRANSFER_FORMAT:
    case TRIAL_TRANSFER_READ_FAILED:
    case TRIAL_TRANSFER_MISSION_READ_FAILED:
    case TRIAL_TRANSFER_WRITE_COMPLETE:
    case TRIAL_TRANSFER_WRITE_FAILED:
    case TRIAL_TRANSFER_FULL:
    case TRIAL_TRANSFER_COPY_COMPLETE:
    case TRIAL_TRANSFER_COPY_FAILED:
    case TRIAL_TRANSFER_COPY_MISSING:
        break;
    default:
        DrawTrialCardActivity();
        break;
    }
    if (phase == TRIAL_TRANSFER_CHECK || phase == TRIAL_TRANSFER_CHECK_DIRECTORY) {
        DrawTrialCardChecking(MenuCardLastPort);
        if (!MenuCardActiveOperation) {
            if (MenuCardCommand == MENU_CARD_OP_ACCEPT) {
                TrialMenuCardCachedCount = 0;
                TrialMenuMissionCounts[MenuCardLastPort + TRIAL_LIST_CARD_1] = 0;
                TrialMenuCardScanIndex = 0;
                if (MenuCardFlags[MenuCardLastPort] & MENU_CARD_UNFORMATTED) {
                    MenuCardFlags[MenuCardLastPort] =
                        (MenuCardFlags[MenuCardLastPort] &
                         ~(MENU_CARD_CHECK_AGAIN | MENU_CARD_ACCEPT_PENDING)) |
                        MENU_CARD_IGNORE_UNFORMATTED;
                    phase = 0;
                } else if (MenuCardDirectoryCounts[MenuCardLastPort]) {
                    phase = TRIAL_TRANSFER_SCAN_DIRECTORY;
                    TrialMenuSelectedMission = 0;
                    TrialMenuMissionListTop = 0;
                } else
                    phase = 0;
            } else if (MenuCardCommand == MENU_CARD_OP_EXIST)
                phase = 0;
        }
    } else if (phase == TRIAL_TRANSFER_SCAN_DIRECTORY) {
        for (; TrialMenuCardScanIndex < MenuCardDirectoryCounts[MenuCardLastPort];
             TrialMenuCardScanIndex++) {
            if (!strncmp(MenuCardDirectory[MenuCardLastPort][TrialMenuCardScanIndex].name,
                         TrialMenuMissionFilePrefix, TRIAL_MISSION_FILE_PREFIX_LENGTH)) {
                phase = TRIAL_TRANSFER_READ_SETTINGS;
                MenuCardPort = MenuCardLastPort;
                strcpy(MenuCardFileName,
                       MenuCardDirectory[MenuCardLastPort][TrialMenuCardScanIndex].name);
                MenuCardTransferOffset = MENU_SAVE_PAYLOAD_OFFSET;
                MenuCardTransferBytes = sizeof(TrialMenuMissionSettings);
                MenuCardOperation = MENU_CARD_OP_READ;
                MenuCardTransferBuffer =
                    &TrialMenuMissionLists[MenuCardLastPort + TRIAL_LIST_CARD_1][TrialMenuCardCachedCount];
                MenuCardFlags[MenuCardLastPort] |= MENU_CARD_READ_PENDING;
                strncpy(TrialMenuCardFileNames[MenuCardLastPort][TrialMenuCardCachedCount],
                        MenuCardDirectory[MenuCardLastPort][TrialMenuCardScanIndex].name,
                        sizeof(TrialMenuCardFileNames[0][0]));
                TrialMenuCardCachedCount++;
                TrialMenuMissionCounts[MenuCardLastPort + TRIAL_LIST_CARD_1]++;
                break;
            }
        }
        if (TrialMenuCardScanIndex >= MenuCardDirectoryCounts[MenuCardLastPort]) {
            phase = 0;
            if (!MenuCardLastPort)
                TrialMenuRestoreStatus = 0;
            if (TrialMenuCardCachedCount)
                DrawTrialCardReading(MenuCardLastPort);
            else
                DrawTrialCardChecking(MenuCardLastPort);
        } else {
            DrawTrialCardReading(MenuCardLastPort);
            TrialMenuCardScanIndex++;
        }
    } else if (phase == TRIAL_TRANSFER_READ_SETTINGS) {
        DrawTrialCardReading(MenuCardLastPort);
        if (!(MenuCardFlags[MenuCardLastPort] & MENU_CARD_READ_PENDING)) {
            if (!MenuCardResult)
                phase = TRIAL_TRANSFER_SCAN_DIRECTORY;
            else
                phase = TRIAL_TRANSFER_READ_FAILED;
        }
    } else if (phase == TRIAL_TRANSFER_READ_FAILED) {
        DrawTrialCardReadFailure(MenuCardLastPort);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            phase = 0;
            MenuCardFlags[MenuCardLastPort] |= MENU_CARD_CHECK_AGAIN;
        }
    } else if (phase == TRIAL_TRANSFER_ACCEPT_READ) {
        DrawTrialCardChecking(MenuCardLastPort);
        if (!MenuCardActiveOperation && MenuCardCommand == MENU_CARD_OP_ACCEPT) {
            if (!MenuCardResult)
                phase = TRIAL_TRANSFER_START_READ;
            else
                phase = TRIAL_TRANSFER_MISSION_READ_FAILED;
        }
    } else if (phase == TRIAL_TRANSFER_START_READ) {
        phase = TRIAL_TRANSFER_READ_MISSION;
        DrawTrialCardReading(MenuCardLastPort);
        MenuCardFlags[MenuCardPort] |= MENU_CARD_READ_PENDING;
        MenuCardOperation = MENU_CARD_OP_READ;
    } else if (phase == TRIAL_TRANSFER_READ_MISSION) {
        DrawTrialCardReading(MenuCardLastPort);
        if (!(MenuCardFlags[MenuCardLastPort] & MENU_CARD_READ_PENDING)) {
            if (!MenuCardResult && TrialEditorMissionData.checksum ==
                CalculateTrialMissionChecksum(&TrialEditorMissionData)) {
                phase = 0;
                loaded = 1;
            } else
                phase = TRIAL_TRANSFER_MISSION_READ_FAILED;
        }
    } else if (phase == TRIAL_TRANSFER_MISSION_READ_FAILED) {
        DrawTrialCardReadFailure(MenuCardLastPort);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            phase = 0;
            MenuCardFlags[MenuCardLastPort] |= MENU_CARD_CHECK_AGAIN;
        }
    } else if (phase == TRIAL_TRANSFER_FORMAT) {
        choice = UpdateTrialCardFormat(1);
        if (choice == TRIAL_DIALOG_DECLINE) {
            TrialMenuCopyDestinationPort = -1;
            phase = 0;
        } else if (choice == TRIAL_DIALOG_ACCEPT) {
            phase = TRIAL_TRANSFER_ACCEPT_NEW;
            MenuCardOperation = MENU_CARD_OP_ACCEPT;
            MenuCardPort = TrialMenuCopyDestinationPort;
            MenuCardFlags[TrialMenuCopyDestinationPort] |= MENU_CARD_ACCEPT_PENDING;
        }
    } else if (phase == TRIAL_TRANSFER_ACCEPT_OVERWRITE) {
        DrawTrialCardChecking(MenuCardLastPort);
        if (!MenuCardActiveOperation && MenuCardCommand == MENU_CARD_OP_ACCEPT) {
            if (!MenuCardResult)
                phase = TRIAL_TRANSFER_START_WRITE;
            else
                phase = TRIAL_TRANSFER_WRITE_FAILED;
        }
    } else if (phase == TRIAL_TRANSFER_START_WRITE) {
        if (TrialMenuCopyDestinationPort < 0) {
            phase = TRIAL_TRANSFER_WRITE;
            DrawTrialCardWriting(MenuCardLastPort);
        } else {
            phase = TRIAL_TRANSFER_WRITE;
            DrawTrialCardCopying(TrialMenuCopyDestinationPort);
            MenuCardPort = TrialMenuCopyDestinationPort;
        }
        MenuCardFlags[MenuCardPort] |= MENU_CARD_WRITE_PENDING;
        MenuCardOperation = MENU_CARD_OP_WRITE;
    } else if (phase == TRIAL_TRANSFER_WRITE) {
        if (TrialMenuCopyDestinationPort < 0) {
            DrawTrialCardWriting(MenuCardLastPort);
            if (!(MenuCardFlags[MenuCardLastPort] & MENU_CARD_WRITE_PENDING)) {
                if (!MenuCardResult)
                    phase = TRIAL_TRANSFER_WRITE_COMPLETE;
                else
                    phase = TRIAL_TRANSFER_WRITE_FAILED;
            }
        } else {
            DrawTrialCardCopying(TrialMenuCopyDestinationPort);
            if (!(MenuCardFlags[TrialMenuCopyDestinationPort] & MENU_CARD_WRITE_PENDING)) {
                phase = TRIAL_TRANSFER_COPY_COMPLETE;
                if (MenuCardResult) {
                    phase = TRIAL_TRANSFER_COPY_FAILED;
                    if (MenuCardResult == MENU_CARD_RESULT_MISSING)
                        phase = TRIAL_TRANSFER_COPY_MISSING;
                }
            }
        }
    } else if (phase == TRIAL_TRANSFER_WRITE_COMPLETE) {
        DrawTrialCardWriteComplete(MenuCardLastPort);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            if (TrialMenuSelectedSettings) {
                UpdateTrialMissionCache(TRIAL_CACHE_PUBLISH, -1, -1);
                phase = 0;
            } else {
                phase = TRIAL_TRANSFER_CHECK_DIRECTORY;
                MenuCardPort = MenuCardLastPort;
                MenuCardFlags[MenuCardLastPort] |= MENU_CARD_CHECK_AGAIN;
                MenuCardOperation = MENU_CARD_OP_ACCEPT;
                MenuCardFlags[MenuCardLastPort] |= MENU_CARD_ACCEPT_PENDING;
            }
        }
    } else if (phase == TRIAL_TRANSFER_WRITE_FAILED) {
        DrawTrialCardWriteFailure(MenuCardLastPort);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            phase = 0;
            MenuCardFlags[MenuCardLastPort] |= MENU_CARD_CHECK_AGAIN;
        }
    } else if (phase == TRIAL_TRANSFER_ACCEPT_NEW) {
        if (TrialMenuCopyDestinationPort < 0) {
            DrawTrialCardChecking(MenuCardLastPort);
            if (!MenuCardActiveOperation && MenuCardCommand == MENU_CARD_OP_ACCEPT) {
                if (!MenuCardResult) {
                    phase = TRIAL_TRANSFER_CREATE_WAIT_FIRST;
                    PrepareTrialMissionTitle();
                    MakeTrialMissionFileName(TrialMenuMissionPath);
                    TrialEditorMissionData.checksum = CalculateTrialMissionChecksum(&TrialEditorMissionData);
                    MenuCardPort = MenuCardLastPort;
                    strcpy(MenuCardFileName, TrialMenuMissionPath);
                    MenuCardTransferBuffer = &TrialEditorMissionData;
                    MenuCardTransferOffset = 0;
                    MenuCardTransferBytes = MENU_SAVE_BLOCK_BYTES;
                } else
                    phase = TRIAL_TRANSFER_WRITE_FAILED;
            }
        } else {
            DrawTrialCardCopying(TrialMenuCopyDestinationPort);
            if (!MenuCardActiveOperation) {
                if (MenuCardCommand == MENU_CARD_OP_EXIST) {
                    MenuCardOperation = MENU_CARD_OP_ACCEPT;
                    MenuCardPort = TrialMenuCopyDestinationPort;
                    MenuCardFlags[TrialMenuCopyDestinationPort] |= MENU_CARD_ACCEPT_PENDING;
                } else if (!MenuCardResult || MenuCardResult == MENU_CARD_RESULT_NEW) {
                    phase = TRIAL_TRANSFER_CREATE;
                    MenuCardPort = TrialMenuCopyDestinationPort;
                    PrepareTrialMissionTitle();
                    MakeTrialMissionFileName(TrialMenuMissionPath);
                    TrialEditorMissionData.checksum = CalculateTrialMissionChecksum(&TrialEditorMissionData);
                    MenuCardPort = TrialMenuCopyDestinationPort;
                    strcpy(MenuCardFileName, TrialMenuMissionPath);
                    MenuCardTransferBuffer = &TrialEditorMissionData;
                    MenuCardTransferOffset = 0;
                    MenuCardTransferBytes = MENU_SAVE_BLOCK_BYTES;
                } else if (MenuCardResult == MENU_CARD_RESULT_UNFORMATTED) {
                    phase = TRIAL_TRANSFER_FORMAT;
                    MenuCardFlags[MenuCardLastPort] = MENU_CARD_CHECK_AGAIN | MENU_CARD_UNFORMATTED;
                } else {
                    if (TrialMenuCopySourcePort >= 0)
                        MenuCardLastPort = TrialMenuCopySourcePort;
                    phase = TRIAL_TRANSFER_COPY_FAILED;
                    if (MenuCardResult == MENU_CARD_RESULT_MISSING)
                        phase = TRIAL_TRANSFER_COPY_MISSING;
                }
            }
        }
    } else if (phase == TRIAL_TRANSFER_CREATE_WAIT_FIRST) {
        if (TrialMenuCopyDestinationPort < 0) {
            phase = TRIAL_TRANSFER_CREATE_WAIT_SECOND;
            DrawTrialCardWriting(MenuCardLastPort);
        } else {
            phase = TRIAL_TRANSFER_CREATE_WAIT_SECOND;
            DrawTrialCardCopying(TrialMenuCopyDestinationPort);
        }
    } else if (phase == TRIAL_TRANSFER_CREATE_WAIT_SECOND) {
        if (TrialMenuCopyDestinationPort < 0) {
            phase = TRIAL_TRANSFER_CREATE;
            DrawTrialCardWriting(MenuCardLastPort);
        } else {
            phase = TRIAL_TRANSFER_CREATE;
            DrawTrialCardCopying(TrialMenuCopyDestinationPort);
        }
    } else if (phase == TRIAL_TRANSFER_CREATE) {
        if (TrialMenuCopyDestinationPort < 0) {
            phase = TRIAL_TRANSFER_START_WRITE;
            DrawTrialCardWriting(MenuCardLastPort);
            SyncMenuMemoryCard(0);
            choice = MemCardCreateFile(MenuCardPort << 4, MenuCardFileName, 1);
            if (choice) {
                phase = TRIAL_TRANSFER_WRITE_FAILED;
                if (choice == MENU_CARD_RESULT_FULL)
                    phase = TRIAL_TRANSFER_FULL;
            }
        } else {
            phase = TRIAL_TRANSFER_START_WRITE;
            DrawTrialCardCopying(TrialMenuCopyDestinationPort);
            SyncMenuMemoryCard(0);
            choice = MemCardCreateFile(TrialMenuCopyDestinationPort << 4, MenuCardFileName, 1);
            if (choice) {
                phase = TRIAL_TRANSFER_COPY_FAILED;
                if (choice == MENU_CARD_RESULT_FULL)
                    phase = TRIAL_TRANSFER_FULL;
            }
        }
    } else if (phase == TRIAL_TRANSFER_COPY_ACCEPT_SOURCE) {
        DrawTrialCardCopying(MenuCardLastPort);
        if (!TrialMenuSelectedPath) {
            if (!MenuCardActiveOperation)
                phase = TRIAL_TRANSFER_COPY_START_READ;
        } else if (!MenuCardActiveOperation) {
            phase = TRIAL_TRANSFER_COPY_FAILED;
            if (!MenuCardResult)
                phase = TRIAL_TRANSFER_COPY_START_READ;
        }
    } else if (phase == TRIAL_TRANSFER_COPY_START_READ) {
        DrawTrialCardCopying(MenuCardLastPort);
        if (!TrialMenuSelectedPath) {
            phase = TRIAL_TRANSFER_COPY_READ;
            StopXaTrack();
            BeginFileRead(TrialMenuMissionPath);
        } else {
            phase = TRIAL_TRANSFER_COPY_READ;
            MenuCardFlags[MenuCardPort] |= MENU_CARD_READ_PENDING;
            MenuCardOperation = MENU_CARD_OP_READ;
        }
    } else if (phase == TRIAL_TRANSFER_COPY_READ) {
        DrawTrialCardCopying(MenuCardLastPort);
        if (!TrialMenuSelectedPath) {
            mission = PollFileRead();
            if (mission) {
                LoadXaArchive(TrialMenuCopyMusicPath, MissionMusicTracks);
                PlayXaTrack(2);
                TrialEditorMissionData = *mission;
                vfree(mission);
                phase = TRIAL_TRANSFER_ACCEPT_NEW;
                MenuCardOperation = MENU_CARD_OP_ACCEPT;
                MenuCardPort = TrialMenuCopyDestinationPort;
                MenuCardFlags[TrialMenuCopyDestinationPort] |= MENU_CARD_ACCEPT_PENDING;
            }
        } else if (!(MenuCardFlags[MenuCardLastPort] & MENU_CARD_READ_PENDING)) {
            if (!MenuCardResult && TrialEditorMissionData.checksum ==
                CalculateTrialMissionChecksum(&TrialEditorMissionData)) {
                phase = TRIAL_TRANSFER_ACCEPT_NEW;
                MenuCardPort = TrialMenuCopyDestinationPort;
                MenuCardOperation = MENU_CARD_OP_ACCEPT;
                MenuCardFlags[TrialMenuCopyDestinationPort] |= MENU_CARD_ACCEPT_PENDING;
            } else
                phase = TRIAL_TRANSFER_COPY_FAILED;
        }
    } else if (phase == TRIAL_TRANSFER_COPY_MISSING) {
        FinishTrialMissionCopy();
        DrawTrialCopyCardMissing(TrialMenuCopyNoticePort);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            phase = 0;
        }
    } else if (phase == TRIAL_TRANSFER_COPY_FAILED) {
        FinishTrialMissionCopy();
        DrawTrialCardCopyFailure(TrialMenuCopyNoticePort);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            phase = 0;
        }
    } else if (phase == TRIAL_TRANSFER_COPY_COMPLETE) {
        FinishTrialMissionCopy();
        DrawTrialCardCopyComplete(TrialMenuCopyNoticePort);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            phase = 0;
        }
    } else if (phase == TRIAL_TRANSFER_FULL) {
        FinishTrialMissionCopy();
        DrawTrialCardFull(MenuCardLastPort);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            phase = 0;
        }
    } else
        phase = 0;

    if (phase)
        *state = phase | (page | TRIAL_TRANSFER_ACTIVE);
    else {
        *state = page;
        TrialMenuCardActivityTicks = 0;
    }
    MenuFontSprite->r = 128;
    MenuFontSprite->g = 128;
    MenuFontSprite->b = 128;
    return loaded;
}
