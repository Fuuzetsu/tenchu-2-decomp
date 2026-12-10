#include "audio.h"
#include "memory.h"
#include "menu_card.h"
#include "pad.h"
#include "save_copy.h"
#include "save_menu.h"

int sprintf(char *destination, const char *format, ...);
int strcmp(const char *first, const char *second);
void *memcpy(void *destination, const void *data, unsigned int size);

int UpdateSaveScreen(void)
{
    char message[64];
    int file_index;
    char *destination;
    const char *data;
    unsigned int alignment;

    /* Choice zero means yes; every nonzero value follows the no branch. */

    if (SaveScreenState != MENU_CARD_SAVE_INIT && (MenuCardFlags[0] & MENU_CARD_MISSING)) {
        switch (SaveScreenState) {
        case MENU_CARD_SAVE_INIT:
        case MENU_CARD_SAVE_CHECK:
        case MENU_CARD_SAVE_DONE:
        case MENU_CARD_SAVE_FAILED:
        case MENU_CARD_SAVE_FORMAT_FAILED:
        case MENU_CARD_SAVE_FORMAT_DONE:
        case MENU_CARD_SAVE_FULL:
        case SAVE_SCREEN_INSERT_CARD:
            break;
        default:
            data = SaveScreenBuffer;
            if (data) {
                vfree((void *)data);
                SaveScreenBuffer = 0;
            }
            SaveScreenState = MENU_CARD_SAVE_MISSING;
            break;
        }
    }
    PollMenuMemoryCard(0);
    switch (SaveScreenState) {
    case MENU_CARD_SAVE_INIT:
        data = SaveScreenBuffer;
        if (data) {
            vfree((void *)data);
            SaveScreenBuffer = 0;
        }
        /* The live checksum changes before the user confirms a write. */
        SaveState->checksum = CalculateSaveChecksum(SaveState);
        SaveScreenTicks = 0;
        SaveScreenState = MENU_CARD_SAVE_CHECK;
    case MENU_CARD_SAVE_CHECK:
        sprintf(message, MenuCardMessages[MENU_CARD_MESSAGE_CHECKING], MenuCardPortLabel);
        DrawCenteredMenuText(message, 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_KEEP_INSERTED], 0, 10, -1);
        if (SaveScreenTicks++ <= MENU_CARD_CHECK_TICKS || MenuCardActiveOperation)
            break;
        SaveScreenTicks = 0;
        SaveScreenChoice = MENU_CARD_NO;
        if (MenuCardFlags[0] & MENU_CARD_MISSING) {
            SaveScreenState = MENU_CARD_SAVE_MISSING;
            break;
        }
        if (MenuCardFlags[0] & MENU_CARD_UNFORMATTED) {
            SaveScreenState = MENU_CARD_SAVE_UNFORMATTED;
            break;
        }
        for (file_index = 0; file_index < MenuCardDirectoryCounts[0]; file_index++) {
            if (strcmp(MenuCardDirectory[0][file_index].name, MenuSaveFileName) == 0)
                break;
        }
        if (file_index >= MenuCardDirectoryCounts[0]) {
            if (MenuCardBlocksUsed[0] == MENU_CARD_USABLE_BLOCKS)
                SaveScreenState = MENU_CARD_SAVE_FULL;
            else
                SaveScreenState = MENU_CARD_SAVE_CONFIRM_CREATE;
            break;
        }
        SaveScreenState = MENU_CARD_SAVE_CONFIRM_OVERWRITE;
        break;
    case MENU_CARD_SAVE_MISSING:
        if (MenuCardMessages[MENU_CARD_MESSAGE_MISSING_DETAIL]) {
            sprintf(message, MenuCardMessages[MENU_CARD_MESSAGE_MISSING], MenuCardPortLabel);
            DrawCenteredMenuText(message, 0, -30, -1);
            sprintf(message, MenuCardMessages[MENU_CARD_MESSAGE_MISSING_DETAIL], MenuCardPortLabel);
        } else
            sprintf(message, MenuCardMessages[MENU_CARD_MESSAGE_MISSING], MenuCardPortLabel);
        DrawCenteredMenuText(message, 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_CONTINUE_WITHOUT_SAVE], 0, 10, -1);
        if (SaveScreenChoice) {
            MenuFontSprite->r = 64;
            MenuFontSprite->g = 64;
            MenuFontSprite->b = 64;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_YES], -40, 30, -1);
            MenuFontSprite->r = 128;
            MenuFontSprite->g = 128;
            MenuFontSprite->b = 128;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_NO], 40, 30, -1);
        } else {
            MenuFontSprite->r = 64;
            MenuFontSprite->g = 64;
            MenuFontSprite->b = 64;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_NO], 40, 30, -1);
            MenuFontSprite->r = 128;
            MenuFontSprite->g = 128;
            MenuFontSprite->b = 128;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_YES], -40, 30, -1);
        }
        if (~MenuPreviousInput & MenuInput & PAD_HORIZONTAL) {
            SaveScreenChoice ^= 1;
            PlaySoundEffect(MENU_SOUND_CURSOR, 127);
        } else if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CANCEL) {
            SaveScreenState = MENU_CARD_SAVE_INIT;
            SaveScreenChoice = MENU_CARD_NO;
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            return 1;
        } else if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            if (!SaveScreenChoice) {
                SaveScreenState = MENU_CARD_SAVE_INIT;
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                SaveScreenChoice = MENU_CARD_NO;
                return 1;
            } else {
                SaveScreenState = SAVE_SCREEN_INSERT_CARD;
                PlaySoundEffect(MENU_SOUND_CANCEL, 127);
                SaveScreenChoice = MENU_CARD_NO;
            }
        }
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_NONE);
        break;
    case MENU_CARD_SAVE_CONFIRM_CREATE:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_CREATE], 0, -10, -1);
        if (SaveScreenChoice) {
            MenuFontSprite->r = 64;
            MenuFontSprite->g = 64;
            MenuFontSprite->b = 64;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_YES], -40, 20, -1);
            MenuFontSprite->r = 128;
            MenuFontSprite->g = 128;
            MenuFontSprite->b = 128;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_NO], 40, 20, -1);
        } else {
            MenuFontSprite->r = 64;
            MenuFontSprite->g = 64;
            MenuFontSprite->b = 64;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_NO], 40, 20, -1);
            MenuFontSprite->r = 128;
            MenuFontSprite->g = 128;
            MenuFontSprite->b = 128;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_YES], -40, 20, -1);
        }
        if (~MenuPreviousInput & MenuInput & PAD_HORIZONTAL) {
            SaveScreenChoice ^= 1;
            PlaySoundEffect(MENU_SOUND_CURSOR, 127);
        } else if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CANCEL) {
            SaveScreenState = MENU_CARD_SAVE_INIT;
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            SaveScreenChoice = MENU_CARD_NO;
            return 1;
        } else if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            if (!SaveScreenChoice) {
                SaveScreenState = MENU_CARD_SAVE_CREATE_FRAME1;
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                SaveScreenChoice = MENU_CARD_NO;
                MenuCardPort = 0;
                MenuCardOperation = MENU_CARD_OP_ACCEPT;
                MenuCardFlags[0] |= MENU_CARD_ACCEPT_PENDING;
            } else {
                SaveScreenState = MENU_CARD_SAVE_INIT;
                PlaySoundEffect(MENU_SOUND_CANCEL, 127);
                SaveScreenChoice = MENU_CARD_NO;
                return 1;
            }
        }
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_NONE);
        break;
    case MENU_CARD_SAVE_CREATE_FRAME1:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_WRITING], 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_KEEP_INSERTED], 0, 10, -1);
        SaveScreenState = MENU_CARD_SAVE_CREATE_FRAME2;
        break;
    case MENU_CARD_SAVE_CREATE_FRAME2:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_WRITING], 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_KEEP_INSERTED], 0, 10, -1);
        SaveScreenState = MENU_CARD_SAVE_CREATE;
        break;
    case MENU_CARD_SAVE_CREATE:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_WRITING], 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_KEEP_INSERTED], 0, 10, -1);
        SyncMenuMemoryCard(MENU_CARD_SYNC_WAIT);
        if (MemCardCreateFile(0, MenuSaveFileName, 1) == MENU_CARD_RESULT_OK) {
            SaveScreenState = MENU_CARD_SAVE_WRITE;
            SaveScreenBuffer = valloc(MENU_SAVE_BLOCK_BYTES);
            InitMenuCardFileHeader((MenuCardFileHeader *)SaveScreenBuffer, MenuSaveTitle);
            /* The unused tail of the 8192-byte allocation is left untouched. */
            destination = SaveScreenBuffer + MENU_SAVE_PAYLOAD_OFFSET;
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
            memcpy(MenuCardFileName, MenuSaveFileName, sizeof(MenuSaveFileName));
            MenuCardTransferBytes = MENU_SAVE_BLOCK_BYTES;
            MenuCardTransferOffset = 0;
            MenuCardOperation = MENU_CARD_OP_WRITE;
            MenuCardTransferBuffer = SaveScreenBuffer;
            MenuCardFlags[MenuCardPort] |= MENU_CARD_WRITE_PENDING;
        } else
            SaveScreenState = MENU_CARD_SAVE_FAILED;
        break;
    case MENU_CARD_SAVE_CONFIRM_OVERWRITE:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_OVERWRITE], 0, -10, -1);
        if (SaveScreenChoice) {
            MenuFontSprite->r = 64;
            MenuFontSprite->g = 64;
            MenuFontSprite->b = 64;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_YES], -40, 20, -1);
            MenuFontSprite->r = 128;
            MenuFontSprite->g = 128;
            MenuFontSprite->b = 128;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_NO], 40, 20, -1);
        } else {
            MenuFontSprite->r = 64;
            MenuFontSprite->g = 64;
            MenuFontSprite->b = 64;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_NO], 40, 20, -1);
            MenuFontSprite->r = 128;
            MenuFontSprite->g = 128;
            MenuFontSprite->b = 128;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_YES], -40, 20, -1);
        }
        if (~MenuPreviousInput & MenuInput & PAD_HORIZONTAL) {
            SaveScreenChoice ^= 1;
            PlaySoundEffect(MENU_SOUND_CURSOR, 127);
        } else if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CANCEL) {
            SaveScreenState = MENU_CARD_SAVE_INIT;
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            SaveScreenChoice = MENU_CARD_NO;
            return 1;
        } else if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            if (!SaveScreenChoice) {
                SaveScreenState = MENU_CARD_SAVE_OVERWRITE;
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                SaveScreenChoice = MENU_CARD_NO;
                MenuCardPort = 0;
                MenuCardOperation = MENU_CARD_OP_ACCEPT;
                MenuCardFlags[0] |= MENU_CARD_ACCEPT_PENDING;
            } else {
                SaveScreenState = MENU_CARD_SAVE_INIT;
                PlaySoundEffect(MENU_SOUND_CANCEL, 127);
                SaveScreenChoice = MENU_CARD_NO;
                return 1;
            }
        }
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_NONE);
        break;
    case MENU_CARD_SAVE_OVERWRITE:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_WRITING], 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_KEEP_INSERTED], 0, 10, -1);
        if (SaveScreenTicks++ <= MENU_CARD_CHECK_TICKS || MenuCardActiveOperation)
            break;
        if (MenuCardResult == MENU_CARD_RESULT_OK) {
            SaveScreenBuffer = valloc(MENU_SAVE_BLOCK_BYTES);
            InitMenuCardFileHeader((MenuCardFileHeader *)SaveScreenBuffer, MenuSaveTitle);
            /* The unused tail of the 8192-byte allocation is left untouched. */
            destination = SaveScreenBuffer + MENU_SAVE_PAYLOAD_OFFSET;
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
            memcpy(MenuCardFileName, MenuSaveFileName, sizeof(MenuSaveFileName));
            MenuCardTransferBytes = MENU_SAVE_BLOCK_BYTES;
            MenuCardOperation = MENU_CARD_OP_WRITE;
            MenuCardTransferOffset = 0;
            SaveScreenState = MENU_CARD_SAVE_WRITE;
            MenuCardTransferBuffer = SaveScreenBuffer;
            MenuCardFlags[MenuCardPort] |= MENU_CARD_WRITE_PENDING;
        } else
            SaveScreenState = MENU_CARD_SAVE_FAILED;
        break;
    case MENU_CARD_SAVE_WRITE:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_WRITING], 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_KEEP_INSERTED], 0, 10, -1);
        if (MenuCardFlags[0] & MENU_CARD_WRITE_PENDING)
            break;
        if (MenuCardResult == MENU_CARD_RESULT_OK)
            SaveScreenState = MENU_CARD_SAVE_DONE;
        else
            SaveScreenState = MENU_CARD_SAVE_FAILED;
        data = SaveScreenBuffer;
        vfree((void *)data);
        SaveScreenBuffer = 0;
        break;
    case MENU_CARD_SAVE_FAILED:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_SAVE_FAILED], 0, -10, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            SaveScreenState = SAVE_SCREEN_CONFIRM_SKIP;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
        }
        break;
    case MENU_CARD_SAVE_DONE:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_SAVE_DONE], 0, -10, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            SaveScreenState = MENU_CARD_SAVE_INIT;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            return 1;
        }
        break;
    case MENU_CARD_SAVE_UNFORMATTED:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_UNFORMATTED], 0, -20, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_UNFORMATTED_DETAIL], 0, 0, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_FORMAT_PROMPT], 0, 20, -1);
        if (SaveScreenChoice) {
            MenuFontSprite->r = 64;
            MenuFontSprite->g = 64;
            MenuFontSprite->b = 64;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_YES], -40, 40, -1);
            MenuFontSprite->r = 128;
            MenuFontSprite->g = 128;
            MenuFontSprite->b = 128;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_NO], 40, 40, -1);
        } else {
            MenuFontSprite->r = 64;
            MenuFontSprite->g = 64;
            MenuFontSprite->b = 64;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_NO], 40, 40, -1);
            MenuFontSprite->r = 128;
            MenuFontSprite->g = 128;
            MenuFontSprite->b = 128;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_YES], -40, 40, -1);
        }
        if (~MenuPreviousInput & MenuInput & PAD_HORIZONTAL) {
            SaveScreenChoice ^= 1;
            PlaySoundEffect(MENU_SOUND_CURSOR, 127);
        } else if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CANCEL) {
            SaveScreenState = MENU_CARD_SAVE_INIT;
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            SaveScreenChoice = MENU_CARD_NO;
            return 1;
        } else if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            if (SaveScreenChoice) {
                SaveScreenState = SAVE_SCREEN_CONFIRM_SKIP;
                PlaySoundEffect(MENU_SOUND_CANCEL, 127);
                SaveScreenChoice = MENU_CARD_NO;
            } else {
                SaveScreenState = MENU_CARD_SAVE_FORMAT_FRAME1;
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                SaveScreenChoice = MENU_CARD_NO;
            }
        }
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_NONE);
        break;
    case MENU_CARD_SAVE_FORMAT_FRAME1:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_FORMATTING], 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_KEEP_INSERTED], 0, 10, -1);
        SaveScreenState = MENU_CARD_SAVE_FORMAT_FRAME2;
        break;
    case MENU_CARD_SAVE_FORMAT_FRAME2:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_FORMATTING], 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_KEEP_INSERTED], 0, 10, -1);
        SaveScreenState = MENU_CARD_SAVE_FORMAT_FRAME3;
        break;
    case MENU_CARD_SAVE_FORMAT_FRAME3:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_FORMATTING], 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_KEEP_INSERTED], 0, 10, -1);
        SaveScreenState = MENU_CARD_SAVE_FORMAT;
        break;
    case MENU_CARD_SAVE_FORMAT:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_FORMATTING], 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_KEEP_INSERTED], 0, 10, -1);
        SyncMenuMemoryCard(MENU_CARD_SYNC_WAIT);
        if (MemCardFormat(0) == MENU_CARD_RESULT_OK)
            SaveScreenState = MENU_CARD_SAVE_FORMAT_DONE;
        else
            SaveScreenState = MENU_CARD_SAVE_FORMAT_FAILED;
        break;
    case MENU_CARD_SAVE_FORMAT_DONE:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_FORMAT_DONE], 0, -10, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            SaveScreenState = MENU_CARD_SAVE_CREATE_FRAME1;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            MenuCardFlags[0] |= MENU_CARD_CHECK_AGAIN;
            MenuCardPort = 0;
            MenuCardOperation = MENU_CARD_OP_ACCEPT;
            MenuCardFlags[0] |= MENU_CARD_ACCEPT_PENDING;
        }
        break;
    case MENU_CARD_SAVE_FORMAT_FAILED:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_FORMAT_FAILED], 0, -10, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            SaveScreenState = SAVE_SCREEN_CONFIRM_SKIP;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
        }
        break;
    case MENU_CARD_SAVE_FULL:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_NO_FREE_SPACE], 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_CONTINUE_WITHOUT_SAVE], 0, 10, -1);
        if (SaveScreenChoice) {
            MenuFontSprite->r = 64;
            MenuFontSprite->g = 64;
            MenuFontSprite->b = 64;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_YES], -40, 30, -1);
            MenuFontSprite->r = 128;
            MenuFontSprite->g = 128;
            MenuFontSprite->b = 128;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_NO], 40, 30, -1);
        } else {
            MenuFontSprite->r = 64;
            MenuFontSprite->g = 64;
            MenuFontSprite->b = 64;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_NO], 40, 30, -1);
            MenuFontSprite->r = 128;
            MenuFontSprite->g = 128;
            MenuFontSprite->b = 128;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_YES], -40, 30, -1);
        }
        if (~MenuPreviousInput & MenuInput & PAD_HORIZONTAL) {
            SaveScreenChoice ^= 1;
            PlaySoundEffect(MENU_SOUND_CURSOR, 127);
        } else if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CANCEL) {
            SaveScreenState = MENU_CARD_SAVE_INIT;
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            SaveScreenChoice = MENU_CARD_NO;
            return 1;
        } else if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            if (!SaveScreenChoice) {
                SaveScreenState = MENU_CARD_SAVE_INIT;
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                SaveScreenChoice = MENU_CARD_NO;
                return 1;
            } else {
                SaveScreenState = SAVE_SCREEN_INSERT_CARD;
                PlaySoundEffect(MENU_SOUND_CANCEL, 127);
                SaveScreenChoice = MENU_CARD_NO;
            }
        }
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_NONE);
        break;
    case SAVE_SCREEN_CONFIRM_SKIP:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_CONTINUE_WITHOUT_SAVE], 0, -10, -1);
        if (SaveScreenChoice) {
            MenuFontSprite->r = 64;
            MenuFontSprite->g = 64;
            MenuFontSprite->b = 64;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_YES], -40, 20, -1);
            MenuFontSprite->r = 128;
            MenuFontSprite->g = 128;
            MenuFontSprite->b = 128;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_NO], 40, 20, -1);
        } else {
            MenuFontSprite->r = 64;
            MenuFontSprite->g = 64;
            MenuFontSprite->b = 64;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_NO], 40, 20, -1);
            MenuFontSprite->r = 128;
            MenuFontSprite->g = 128;
            MenuFontSprite->b = 128;
            DrawCenteredMenuText(MenuCardChoices[MENU_CARD_YES], -40, 20, -1);
        }
        if (~MenuPreviousInput & MenuInput & PAD_HORIZONTAL) {
            SaveScreenChoice ^= 1;
            PlaySoundEffect(MENU_SOUND_CURSOR, 127);
        } else if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CANCEL) {
            SaveScreenState = MENU_CARD_SAVE_INIT;
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            SaveScreenChoice = MENU_CARD_NO;
            return 1;
        } else if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            if (!SaveScreenChoice) {
                SaveScreenState = MENU_CARD_SAVE_INIT;
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                SaveScreenChoice = MENU_CARD_NO;
                return 1;
            } else {
                SaveScreenState = SAVE_SCREEN_INSERT_CARD;
                PlaySoundEffect(MENU_SOUND_CANCEL, 127);
                SaveScreenChoice = MENU_CARD_NO;
            }
        }
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_NONE);
        break;
    case SAVE_SCREEN_INSERT_CARD:
        sprintf(message, MenuCardMessages[MENU_CARD_MESSAGE_INSERT_CARD], MenuCardPortLabel);
        DrawCenteredMenuText(message, 0, -10, -1);
        sprintf(message, MenuCardMessages[MENU_CARD_MESSAGE_INSERT_CARD_DETAIL], MenuCardPortLabel);
        DrawCenteredMenuText(message, 0, 10, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            SaveScreenState = MENU_CARD_SAVE_INIT;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
        }
        break;
    default:
        break;
    }
    return 0;
}
