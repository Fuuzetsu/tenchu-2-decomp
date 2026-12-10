#include "trial_menu_overlay.h"
#include "menu_card.h"
#include "memory.h"
#include "audio.h"
#include "pad.h"
#include "save_copy.h"

int sprintf(char *destination, const char *format, ...);
int strcmp(const char *first, const char *second);

static inline void SetProgressSaveTextColor(int color)
{
    MenuFontSprite->r = color;
    MenuFontSprite->g = color;
    MenuFontSprite->b = color;
}

static inline void DrawProgressSaveChoices(short yes_y, short no_y)
{
    if (TrialProgressSaveChoice) {
        SetProgressSaveTextColor(64);
        DrawCenteredTrialMenuText(MenuCardChoices[MENU_CARD_YES], 0, yes_y, -1);
        SetProgressSaveTextColor(128);
        DrawCenteredTrialMenuText(MenuCardChoices[MENU_CARD_NO], 0, no_y, -1);
    } else {
        SetProgressSaveTextColor(64);
        DrawCenteredTrialMenuText(MenuCardChoices[MENU_CARD_NO], 0, no_y, -1);
        SetProgressSaveTextColor(128);
        DrawCenteredTrialMenuText(MenuCardChoices[MENU_CARD_YES], 0, yes_y, -1);
    }
}

static inline void DrawProgressSaveWriting(void)
{
    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_WRITING], 0, -30, -1);
    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_KEEP_INSERTED], 0, -10, -1);
}

static inline void DrawProgressSaveFormatting(void)
{
    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_FORMATTING], 0, -30, -1);
    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_KEEP_INSERTED], 0, -10, -1);
}

/* Preset records share the campaign save on card slot one. The results-save
 * dispatcher waits for RETURN_CALLER; the ordinary pending return is page 7. */
int UpdateTrialProgressSave(void)
{
    char message[64];
    int file_index;
    char *destination;
    const char *data;
    unsigned int alignment;
    volatile short *repeat_ticks = &TrialMenuRepeatTicks;
    volatile int *initialize_page = &TrialMenuInitializePage;

    /* Keep the input reset before the page-initialization handoff. */
    *repeat_ticks = 0;
    if (*initialize_page) {
        *initialize_page = 0;
        TrialProgressSavePhase = TRIAL_PROGRESS_INIT;
    }
    DrawBackground(TrialMenuPageBackground, 2047);
    if (MenuCardFlags[0] & MENU_CARD_MISSING) {
        switch (TrialProgressSavePhase) {
        case TRIAL_PROGRESS_INIT:
        case TRIAL_PROGRESS_CHECK:
        case TRIAL_PROGRESS_COMPLETE:
        case TRIAL_PROGRESS_FAILED:
        case TRIAL_PROGRESS_FORMAT_FAILED:
        case TRIAL_PROGRESS_FORMAT_COMPLETE:
        case TRIAL_PROGRESS_FULL:
        case TRIAL_PROGRESS_INSERT_CARD:
        case TRIAL_PROGRESS_WAIT_EXIT:
        case TRIAL_PROGRESS_FINISHED:
            break;
        default:
            data = TrialProgressSaveBuffer;
            if (data) {
                vfree((void *)data);
                TrialProgressSaveBuffer = 0;
            }
            TrialProgressSavePhase = TRIAL_PROGRESS_MISSING;
            break;
        }
    }
    if (TrialProgressSavePhase != TRIAL_PROGRESS_WAIT_EXIT &&
        TrialProgressSavePhase != TRIAL_PROGRESS_FINISHED)
        PollMenuMemoryCard(0);
    if (!MenuCardActiveOperation) {
        if ((unsigned int)(MenuCardCommand - MENU_CARD_OP_EXIST) < 2 &&
            MenuCardResult == MENU_CARD_RESULT_NEW)
            TrialMenuRestoreStatus = 1;
    }
    switch (TrialProgressSavePhase) {
    case TRIAL_PROGRESS_INIT:
        data = TrialProgressSaveBuffer;
        if (data) {
            vfree((void *)data);
            TrialProgressSaveBuffer = 0;
        }
        /* The live checksum changes before any write confirmation. */
        SaveState->checksum = CalculateSaveChecksum(SaveState);
        TrialProgressSaveTicks = 0;
        TrialProgressSavePhase = TRIAL_PROGRESS_SYNC;
        /* fall through */
    case TRIAL_PROGRESS_SYNC:
        SyncMenuMemoryCard(0);
        if (MenuCardCommand == MENU_CARD_OP_EXIST) {
            if (MenuCardResult != MENU_CARD_RESULT_MISSING)
                TrialProgressSavePhase = TRIAL_PROGRESS_CHECK;
            else
                TrialProgressSavePhase = TRIAL_PROGRESS_MISSING;
        }
        break;
    case TRIAL_PROGRESS_CHECK:
        sprintf(message, TrialMenuCardMessages[TRIAL_CARD_MESSAGE_CHECKING], TrialProgressSavePortLabel);
        DrawCenteredTrialMenuText(message, 0, -35, -1);
        sprintf(message, TrialMenuCardMessages[TRIAL_CARD_MESSAGE_CHECKING_DETAIL], TrialProgressSavePortLabel);
        DrawCenteredTrialMenuText(message, 0, -18, -1);
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_KEEP_INSERTED], 0, -1, -1);
        if (TrialProgressSaveTicks++ > 60 && !MenuCardActiveOperation) {
            TrialProgressSaveChoice = MENU_CARD_NO;
            if (MenuCardFlags[0] & MENU_CARD_MISSING)
                TrialProgressSavePhase = TRIAL_PROGRESS_MISSING;
            else if (MenuCardFlags[0] & MENU_CARD_UNFORMATTED)
                TrialProgressSavePhase = TRIAL_PROGRESS_UNFORMATTED;
            else {
                for (file_index = 0; file_index < MenuCardDirectoryCounts[0]; file_index++) {
                    if (!strcmp(MenuCardDirectory[0][file_index].name, TrialProgressSaveFileName))
                        break;
                }
                if (file_index >= MenuCardDirectoryCounts[0]) {
                    if (MenuCardBlocksUsed[0] == MENU_CARD_USABLE_BLOCKS)
                        TrialProgressSavePhase = TRIAL_PROGRESS_FULL;
                    else
                        TrialProgressSavePhase = TRIAL_PROGRESS_CONFIRM_CREATE;
                } else
                    TrialProgressSavePhase = TRIAL_PROGRESS_CONFIRM_OVERWRITE;
            }
        }
        break;
    case TRIAL_PROGRESS_MISSING:
        if (TrialMenuCardMessages[TRIAL_CARD_MESSAGE_MISSING_DETAIL]) {
            sprintf(message, TrialMenuCardMessages[TRIAL_CARD_MESSAGE_MISSING], TrialMenuDigitNames[1]);
            DrawCenteredTrialMenuText(message, 0, -65, -1);
            sprintf(message, TrialMenuCardMessages[TRIAL_CARD_MESSAGE_MISSING_DETAIL], TrialMenuDigitNames[1]);
        } else
            sprintf(message, TrialMenuCardMessages[TRIAL_CARD_MESSAGE_MISSING], TrialMenuDigitNames[1]);
        DrawCenteredTrialMenuText(message, 0, -45, -1);
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_CONTINUE_WITHOUT_SAVE], 0, -29, -1);
        DrawProgressSaveChoices(-10, 5);
        if (TrialMenuPressedInput & (PAD_UP | PAD_DOWN)) {
            TrialProgressSaveChoice ^= 1;
            PlaySoundEffect(MENU_SOUND_CURSOR, 127);
        } else if (TrialMenuPressedInput & MENU_BUTTON_CANCEL) {
            TrialProgressSavePhase = TRIAL_PROGRESS_WAIT_EXIT;
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            TrialProgressSaveChoice = MENU_CARD_NO;
        } else if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            if (TrialProgressSaveChoice) {
                TrialProgressSavePhase = TRIAL_PROGRESS_INSERT_CARD;
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                TrialProgressSaveChoice = MENU_CARD_NO;
            } else {
                TrialProgressSavePhase = TRIAL_PROGRESS_WAIT_EXIT;
                PlaySoundEffect(MENU_SOUND_CANCEL, 127);
                TrialProgressSaveChoice = MENU_CARD_NO;
            }
        }
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_NONE);
        break;
    case TRIAL_PROGRESS_CONFIRM_CREATE:
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_CONFIRM_NEW_FILE], 0, -35, -1);
        DrawProgressSaveChoices(-18, -1);
        if (TrialMenuPressedInput & (PAD_UP | PAD_DOWN)) {
            TrialProgressSaveChoice ^= 1;
            PlaySoundEffect(MENU_SOUND_CURSOR, 127);
        } else if (TrialMenuPressedInput & MENU_BUTTON_CANCEL) {
            TrialProgressSavePhase = TRIAL_PROGRESS_WAIT_EXIT;
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            TrialProgressSaveChoice = MENU_CARD_NO;
        } else if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            if (!TrialProgressSaveChoice) {
                TrialProgressSavePhase = TRIAL_PROGRESS_CREATE_WAIT_FIRST;
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                TrialProgressSaveChoice = MENU_CARD_NO;
                MenuCardPort = 0;
                MenuCardFlags[0] |= MENU_CARD_ACCEPT_PENDING;
                MenuCardOperation = MENU_CARD_OP_ACCEPT;
            } else {
                TrialProgressSavePhase = TRIAL_PROGRESS_WAIT_EXIT;
                PlaySoundEffect(MENU_SOUND_CANCEL, 127);
                TrialProgressSaveChoice = MENU_CARD_NO;
            }
        }
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_NONE);
        break;
    case TRIAL_PROGRESS_CREATE_WAIT_FIRST:
        DrawProgressSaveWriting();
        TrialProgressSavePhase = TRIAL_PROGRESS_CREATE_WAIT_SECOND;
        break;
    case TRIAL_PROGRESS_CREATE_WAIT_SECOND:
        DrawProgressSaveWriting();
        TrialProgressSavePhase = TRIAL_PROGRESS_CREATE;
        break;
    case TRIAL_PROGRESS_CREATE:
        DrawProgressSaveWriting();
        SyncMenuMemoryCard(0);
        if (!MemCardCreateFile(0, TrialProgressSaveFileName, 1)) {
            TrialProgressSavePhase = TRIAL_PROGRESS_WRITE;
            TrialProgressSaveBuffer = valloc(MENU_SAVE_BLOCK_BYTES);
            InitTrialProgressSaveHeader((MenuCardFileHeader *)TrialProgressSaveBuffer,
                                       TrialProgressSaveTitle);
            /* The rest of the 8 KiB allocation is left untouched. */
            destination = TrialProgressSaveBuffer + MENU_SAVE_PAYLOAD_OFFSET;
            data = (const char *)SaveState;
            alignment = (unsigned int)destination & 3;

            if (alignment) {
                do {
                    *(SaveUnalignedCopyBlock *)destination =
                        *(const SaveUnalignedCopyBlock *)data;
                    data += sizeof(SaveUnalignedCopyBlock);
                    destination += sizeof(SaveUnalignedCopyBlock);
                } while (data != (const char *)SaveState + sizeof(GameSaveState) -
                                  sizeof(SaveCopyTail));
            } else {
                do {
                    *(SaveAlignedCopyBlock *)destination =
                        *(const SaveAlignedCopyBlock *)data;
                    data += sizeof(SaveAlignedCopyBlock);
                    destination += sizeof(SaveAlignedCopyBlock);
                } while (data != (const char *)SaveState + sizeof(GameSaveState) -
                                  sizeof(SaveCopyTail));
            }
            *(SaveCopyTail *)destination = *(const SaveCopyTail *)data;
            MenuCardPort = 0;
            __builtin_memcpy(MenuCardFileName, TrialProgressSaveFileName,
                             sizeof(TrialProgressSaveFileName));
            MenuCardTransferOffset = 0;
            MenuCardTransferBytes = MENU_SAVE_BLOCK_BYTES;
            MenuCardOperation = MENU_CARD_OP_WRITE;
            MenuCardTransferBuffer = TrialProgressSaveBuffer;
            MenuCardFlags[MenuCardPort] |= MENU_CARD_WRITE_PENDING;
        } else
            TrialProgressSavePhase = TRIAL_PROGRESS_FAILED;
        break;
    case TRIAL_PROGRESS_CONFIRM_OVERWRITE:
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_OVERWRITE], 0, -35, -1);
        DrawProgressSaveChoices(-18, -1);
        if (TrialMenuPressedInput & (PAD_UP | PAD_DOWN)) {
            TrialProgressSaveChoice ^= 1;
            PlaySoundEffect(MENU_SOUND_CURSOR, 127);
        } else if (TrialMenuPressedInput & MENU_BUTTON_CANCEL) {
            TrialProgressSavePhase = TRIAL_PROGRESS_WAIT_EXIT;
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            TrialProgressSaveChoice = MENU_CARD_NO;
        } else if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            if (!TrialProgressSaveChoice) {
                TrialProgressSavePhase = TRIAL_PROGRESS_WRITE;
                TrialProgressSaveChoice = MENU_CARD_NO;
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                TrialProgressSaveBuffer = valloc(MENU_SAVE_BLOCK_BYTES);
                InitTrialProgressSaveHeader((MenuCardFileHeader *)TrialProgressSaveBuffer,
                                           TrialProgressSaveTitle);
                /* The rest of the 8 KiB allocation is left untouched. */
                destination = TrialProgressSaveBuffer + MENU_SAVE_PAYLOAD_OFFSET;
                data = (const char *)SaveState;
                alignment = (unsigned int)destination & 3;

                if (alignment) {
                    do {
                        *(SaveUnalignedCopyBlock *)destination =
                            *(const SaveUnalignedCopyBlock *)data;
                        data += sizeof(SaveUnalignedCopyBlock);
                        destination += sizeof(SaveUnalignedCopyBlock);
                    } while (data != (const char *)SaveState + sizeof(GameSaveState) -
                                      sizeof(SaveCopyTail));
                } else {
                    do {
                        *(SaveAlignedCopyBlock *)destination =
                            *(const SaveAlignedCopyBlock *)data;
                        data += sizeof(SaveAlignedCopyBlock);
                        destination += sizeof(SaveAlignedCopyBlock);
                    } while (data != (const char *)SaveState + sizeof(GameSaveState) -
                                      sizeof(SaveCopyTail));
                }
                *(SaveCopyTail *)destination = *(const SaveCopyTail *)data;
                MenuCardPort = 0;
                __builtin_memcpy(MenuCardFileName, TrialProgressSaveFileName,
                                 sizeof(TrialProgressSaveFileName));
                MenuCardTransferOffset = 0;
                MenuCardTransferBytes = MENU_SAVE_BLOCK_BYTES;
                MenuCardOperation = MENU_CARD_OP_WRITE;
                MenuCardTransferBuffer = TrialProgressSaveBuffer;
                MenuCardFlags[MenuCardPort] |= MENU_CARD_WRITE_PENDING;
            } else {
                TrialProgressSavePhase = TRIAL_PROGRESS_WAIT_EXIT;
                PlaySoundEffect(MENU_SOUND_CANCEL, 127);
                TrialProgressSaveChoice = MENU_CARD_NO;
            }
        }
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_NONE);
        break;
    case TRIAL_PROGRESS_WRITE:
        DrawProgressSaveWriting();
        if (!(MenuCardFlags[0] & MENU_CARD_WRITE_PENDING)) {
            if (!MenuCardResult)
                TrialProgressSavePhase = TRIAL_PROGRESS_COMPLETE;
            else
                TrialProgressSavePhase = TRIAL_PROGRESS_FAILED;
            data = TrialProgressSaveBuffer;
            vfree((void *)data);
            TrialProgressSaveBuffer = 0;
        }
        break;
    case TRIAL_PROGRESS_FAILED:
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_WRITE_FAILED], 0, -20, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            TrialProgressSavePhase = TRIAL_PROGRESS_CONFIRM_ABANDON;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            MenuCardFlags[0] |= MENU_CARD_CHECK_AGAIN;
        }
        break;
    case TRIAL_PROGRESS_COMPLETE:
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_WRITE_COMPLETE], 0, -20, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            TrialProgressSavePhase = TRIAL_PROGRESS_WAIT_EXIT;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
        }
        break;
    case TRIAL_PROGRESS_UNFORMATTED:
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_UNFORMATTED], 0, -30, -1);
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_UNFORMATTED_DETAIL], 0, -10, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            TrialProgressSavePhase = TRIAL_PROGRESS_CONFIRM_FORMAT;
        }
        break;
    case TRIAL_PROGRESS_CONFIRM_FORMAT:
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_FORMAT_PROMPT], 0, -35, -1);
        DrawProgressSaveChoices(-18, -1);
        if (TrialMenuPressedInput & (PAD_UP | PAD_DOWN)) {
            TrialProgressSaveChoice ^= 1;
            PlaySoundEffect(MENU_SOUND_CURSOR, 127);
        } else if (TrialMenuPressedInput & MENU_BUTTON_CANCEL) {
            TrialProgressSavePhase = TRIAL_PROGRESS_WAIT_EXIT;
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            TrialProgressSaveChoice = MENU_CARD_NO;
        } else if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            if (TrialProgressSaveChoice) {
                TrialProgressSavePhase = TRIAL_PROGRESS_CONFIRM_ABANDON;
                PlaySoundEffect(MENU_SOUND_CANCEL, 127);
                TrialProgressSaveChoice = MENU_CARD_NO;
            } else {
                TrialProgressSavePhase = TRIAL_PROGRESS_FORMAT_WAIT_FIRST;
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                TrialProgressSaveChoice = MENU_CARD_NO;
            }
        }
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_NONE);
        break;
    case TRIAL_PROGRESS_FORMAT_WAIT_FIRST:
        DrawProgressSaveFormatting();
        TrialProgressSavePhase = TRIAL_PROGRESS_FORMAT_WAIT_SECOND;
        break;
    case TRIAL_PROGRESS_FORMAT_WAIT_SECOND:
        DrawProgressSaveFormatting();
        TrialProgressSavePhase = TRIAL_PROGRESS_FORMAT_WAIT_THIRD;
        break;
    case TRIAL_PROGRESS_FORMAT_WAIT_THIRD:
        DrawProgressSaveFormatting();
        TrialProgressSavePhase = TRIAL_PROGRESS_FORMAT;
        break;
    case TRIAL_PROGRESS_FORMAT:
        DrawProgressSaveFormatting();
        SyncMenuMemoryCard(0);
        if (!MemCardFormat(0))
            TrialProgressSavePhase = TRIAL_PROGRESS_FORMAT_COMPLETE;
        else
            TrialProgressSavePhase = TRIAL_PROGRESS_FORMAT_FAILED;
        break;
    case TRIAL_PROGRESS_FORMAT_COMPLETE:
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_FORMAT_COMPLETE], 0, -20, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            TrialProgressSavePhase = TRIAL_PROGRESS_CREATE_WAIT_FIRST;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            MenuCardPort = 0;
            MenuCardFlags[0] |= MENU_CARD_CHECK_AGAIN;
            MenuCardOperation = MENU_CARD_OP_ACCEPT;
            MenuCardFlags[0] |= MENU_CARD_ACCEPT_PENDING;
        }
        break;
    case TRIAL_PROGRESS_FORMAT_FAILED:
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_FORMAT_FAILED], 0, -20, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            TrialProgressSavePhase = TRIAL_PROGRESS_CONFIRM_ABANDON;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            MenuCardFlags[0] |= MENU_CARD_CHECK_AGAIN;
        }
        break;
    case TRIAL_PROGRESS_FULL:
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_FULL], 0, -45, -1);
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_FULL_DETAIL], 0, -29, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            TrialProgressSavePhase = TRIAL_PROGRESS_CONFIRM_ABANDON;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            TrialProgressSaveChoice = MENU_CARD_NO;
        }
        break;
    case TRIAL_PROGRESS_CONFIRM_ABANDON:
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_CONTINUE_WITHOUT_SAVE], 0, -35, -1);
        DrawProgressSaveChoices(-18, -1);
        if (TrialMenuPressedInput & (PAD_UP | PAD_DOWN)) {
            TrialProgressSaveChoice ^= 1;
            PlaySoundEffect(MENU_SOUND_CURSOR, 127);
        } else if (TrialMenuPressedInput & MENU_BUTTON_CANCEL) {
            TrialProgressSavePhase = TRIAL_PROGRESS_WAIT_EXIT;
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            TrialProgressSaveChoice = MENU_CARD_NO;
        } else if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            if (TrialProgressSaveChoice) {
                TrialProgressSavePhase = TRIAL_PROGRESS_INSERT_CARD;
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                TrialProgressSaveChoice = MENU_CARD_NO;
            } else {
                TrialProgressSavePhase = TRIAL_PROGRESS_WAIT_EXIT;
                PlaySoundEffect(MENU_SOUND_CANCEL, 127);
                TrialProgressSaveChoice = MENU_CARD_NO;
            }
        }
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_NONE);
        break;
    case TRIAL_PROGRESS_INSERT_CARD:
        sprintf(message, TrialMenuCardMessages[TRIAL_CARD_MESSAGE_INSERT_CARD], TrialMenuDigitNames[1]);
        DrawCenteredTrialMenuText(message, 0, -30, -1);
        sprintf(message, TrialMenuCardMessages[TRIAL_CARD_MESSAGE_INSERT_CARD_DETAIL], TrialMenuDigitNames[1]);
        DrawCenteredTrialMenuText(message, 0, -10, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            TrialProgressSavePhase = TRIAL_PROGRESS_INIT;
            MenuCardFlags[0] |= MENU_CARD_CHECK_AGAIN;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
        }
        break;
    case TRIAL_PROGRESS_WAIT_EXIT:
        if (!MenuCardActiveOperation) {
            TrialProgressSavePhase = TRIAL_PROGRESS_FINISHED;
            return TRIAL_MENU_RETURN_CALLER;
        }
        PollMenuMemoryCard(0);
        break;
    case TRIAL_PROGRESS_FINISHED:
        break;
    }
    return TRIAL_MENU_SAVE_LIST;
}
