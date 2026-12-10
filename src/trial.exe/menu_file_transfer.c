#include "trial_menu.h"
#include "menu_card.h"
#include "audio.h"
#include "pad.h"

char *strcpy(char *destination, const char *source);
char *strncpy(char *destination, const char *source, unsigned int count);
int strncmp(const char *left, const char *right, unsigned int count);

/* The state word keeps the file page in its low nibble. Directory scans read
 * only the 128-byte settings slice; writes publish the whole 8 KiB mission.
 */
int UpdateTrialFileTransfer(unsigned short *state)
{
    int phase = *state & TRIAL_TRANSFER_PHASE_MASK;
    int page = *state & TRIAL_TRANSFER_PAGE_MASK;
    int result;

    if (!phase)
        phase = TRIAL_TRANSFER_CHECK_DIRECTORY;
    MenuFontSprite->r = 0;
    MenuFontSprite->g = 0;
    MenuFontSprite->b = 0;
    switch (phase) {
    case TRIAL_TRANSFER_FORMAT:
    case TRIAL_TRANSFER_READ_FAILED:
    case TRIAL_TRANSFER_MISSION_READ_FAILED: /* Original inactive phase: suppress activity, then reset below. */
    case TRIAL_TRANSFER_WRITE_COMPLETE:
    case TRIAL_TRANSFER_WRITE_FAILED:
    case TRIAL_TRANSFER_FULL:
        break;
    default:
        DrawTrialCardActivity();
        break;
    }
    if (phase == TRIAL_TRANSFER_CHECK || phase == TRIAL_TRANSFER_CHECK_DIRECTORY) {
        DrawTrialCardChecking(MenuCardLastPort);
        if (!MenuCardActiveOperation) {
            if (MenuCardCommand == MENU_CARD_OP_ACCEPT) {
                TrialMenuMissionCounts[MenuCardLastPort + TRIAL_LIST_CARD_1] = 0;
                TrialMenuCardCachedCount = 0;
                TrialMenuCardScanIndex = 0;
                if (MenuCardFlags[MenuCardLastPort] & MENU_CARD_UNFORMATTED)
                    phase = TRIAL_TRANSFER_FORMAT;
                else if (MenuCardDirectoryCounts[MenuCardLastPort]) {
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
                         TrialMissionFilePrefix, TRIAL_MISSION_FILE_PREFIX_LENGTH)) {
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
    } else if (phase == TRIAL_TRANSFER_FORMAT) {
        result = UpdateTrialCardFormat(0);
        if (result == TRIAL_DIALOG_DECLINE)
            phase = 0;
        else if (result == TRIAL_DIALOG_ACCEPT) {
            phase = TRIAL_TRANSFER_ACCEPT_NEW;
            MenuCardOperation = MENU_CARD_OP_ACCEPT;
            MenuCardPort = MenuCardLastPort;
            MenuCardFlags[MenuCardLastPort] |= MENU_CARD_ACCEPT_PENDING;
            PrepareTrialMissionTitle();
            MakeTrialMissionFileName(TrialMenuMissionPath);
            TrialEditorMissionData.checksum = CalculateTrialMissionChecksum(&TrialEditorMissionData);
            MenuCardPort = MenuCardLastPort;
            strcpy(MenuCardFileName, TrialMenuMissionPath);
            MenuCardTransferBuffer = &TrialEditorMissionData;
            MenuCardTransferOffset = 0;
            MenuCardTransferBytes = MENU_SAVE_BLOCK_BYTES;
            TrialMenuFileSaveMode = TRIAL_FILE_SAVE_NEW;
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
        phase = TRIAL_TRANSFER_WRITE;
        DrawTrialCardWriting(MenuCardLastPort);
        MenuCardOperation = MENU_CARD_OP_WRITE;
        MenuCardFlags[MenuCardPort] |= MENU_CARD_WRITE_PENDING;
    } else if (phase == TRIAL_TRANSFER_WRITE) {
        DrawTrialCardWriting(MenuCardLastPort);
        if (!(MenuCardFlags[MenuCardLastPort] & MENU_CARD_WRITE_PENDING)) {
            if (!MenuCardResult)
                phase = TRIAL_TRANSFER_WRITE_COMPLETE;
            else
                phase = TRIAL_TRANSFER_WRITE_FAILED;
        }
    } else if (phase == TRIAL_TRANSFER_WRITE_COMPLETE) {
        DrawTrialCardWriteComplete(MenuCardLastPort);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            if (TrialMenuFileSaveMode == TRIAL_FILE_SAVE_OVERWRITE) {
                UpdateTrialMissionCache(TRIAL_CACHE_PUBLISH, -1, -1);
                phase = 0;
            } else {
                phase = TRIAL_TRANSFER_CHECK_DIRECTORY;
                TrialMenuSelectedSettings = 0;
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
    } else if (phase == TRIAL_TRANSFER_CREATE_WAIT_FIRST) {
        phase = TRIAL_TRANSFER_CREATE_WAIT_SECOND;
        DrawTrialCardWriting(MenuCardLastPort);
    } else if (phase == TRIAL_TRANSFER_CREATE_WAIT_SECOND) {
        phase = TRIAL_TRANSFER_CREATE;
        DrawTrialCardWriting(MenuCardLastPort);
    } else if (phase == TRIAL_TRANSFER_CREATE) {
        phase = TRIAL_TRANSFER_START_WRITE;
        DrawTrialCardWriting(MenuCardLastPort);
        SyncMenuMemoryCard(0);
        result = MemCardCreateFile(MenuCardPort << 4, MenuCardFileName, 1);
        if (result) {
            if (result == MENU_CARD_RESULT_FULL)
                phase = TRIAL_TRANSFER_FULL;
            else
                phase = TRIAL_TRANSFER_WRITE_FAILED;
        }
    } else if (phase == TRIAL_TRANSFER_FULL) {
        DrawTrialCardFull(MenuCardLastPort);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            TrialMenuCopyDestinationPort = -1;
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
    return 0;
}
