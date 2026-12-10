#include "audio.h"
#include "memory.h"
#include "menu.h"
#include "pad.h"
#include "save_state.h"

int sprintf(char *destination, const char *format, ...);
char *strcpy(char *destination, const char *source);

void RunRecordsMenu(void)
{
    char message[80];
    GsSPRITE *stage_sprite, *sprite;
    /* Input snapshots, then the displayed row and stage-name indices. */
    int row;
    int character, selected, first;
    int index;
    MissionRecord *record;

    DrawRecordNumbers(0, 0, 0);
    first = selected = character = MENU_CHARACTER_RIKIMARU;
    stage_sprite = CreateSprite(LoadTimImage(OptionsLargeFontData));
    stage_sprite->mx = (stage_sprite->w >>= 1) >> 1;
    stage_sprite->h /= 20;
    stage_sprite->my = stage_sprite->h >> 1;
    stage_sprite->attribute |= 0x50000000;
    FreeBackground(MenuBackground);
    MenuBackground = 0;
    sprite = GetMenuSprite(22);
    sprite->scalex = 0x1555;
    sprite->attribute |= 0x40000000;
    MenuFade = 240;
    RecordImageLayout[0].frame = 0;

    for (;;) {
        MenuPreviousInput = MenuInput;
        MenuInput = ReadPadPorts();
        if (MenuPreviousInput == 0 && MenuFade == 0) {
            row = character;
            index = selected;

            if (MenuInput == PAD_LEFT) {
                selected = first = 0;
                character = (character + (MENU_CHARACTER_COUNT - 1)) % MENU_CHARACTER_COUNT;
                if (!(SaveState->game_flags & GAME_FLAG_TATSUMARU_UNLOCKED) &&
                    character == MENU_CHARACTER_TATSUMARU)
                    character = MENU_CHARACTER_AYAME;
            } else if (MenuInput == PAD_RIGHT) {
                selected = first = 0;
                character = (character + 1) % MENU_CHARACTER_COUNT;
                if (!(SaveState->game_flags & GAME_FLAG_TATSUMARU_UNLOCKED) &&
                    character == MENU_CHARACTER_TATSUMARU)
                    character = MENU_CHARACTER_RIKIMARU;
            } else if (MenuInput == PAD_UP && selected > 0) {
                selected--;
                if (selected < first)
                    first = selected;
            } else if (MenuInput == PAD_DOWN && selected < MENU_RECORD_MISSION_SLOTS - 1 &&
                       SaveState->records[character][selected + 1].time_tenths &&
                       RecordStageOrder[character][selected + 1] != MENU_RECORD_STAGE_END) {
                selected++;
                if (selected > first + (MENU_RECORD_VISIBLE_ROWS - 1))
                    first = selected - (MENU_RECORD_VISIBLE_ROWS - 1);
            } else if (MenuInput == MENU_BUTTON_CANCEL) {
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                MenuFade = -8;
            }
            if (row != character) {
                RecordImageLayout[0].frame = character;
                PlaySoundEffect(MENU_SOUND_CURSOR, 127);
            } else if (index != selected)
                PlaySoundEffect(MENU_SOUND_CURSOR, 127);
        }
        if (MenuFade > 0)
            MenuFade -= 8;
        else if (MenuFade < 0) {
            MenuFade -= 8;
            if (MenuFade < -240)
                break;
        }
        if (MenuFade)
            ClearMenuScreen(MenuFade);

        for (row = 0; row < MENU_RECORD_VISIBLE_ROWS; row++) {
            if (first + row >= MENU_RECORD_MISSION_SLOTS ||
                RecordStageOrder[character][first + row] == MENU_RECORD_STAGE_END)
                continue;
            for (index = 0; index < MenuStageCount; index++)
                if (RecordStageOrder[character][first + row] == MenuStageIds[index])
                    break;
            MenuFontSprite->g = MenuFontSprite->b =
                first + row != selected ? MenuFontSprite->r : 32;
            if (SaveState->records[character][first + row].time_tenths == 0) {
                RecordImageLayout[row + 3].flags.bits = 0;
                continue;
            }
            /* The original formats the name here without drawing that string. */
            sprintf(message, "_%s", MenuStageNames[index]);
            index = RecordStageOrder[character][first + row];
            if (first + row == selected)
                stage_sprite->r = stage_sprite->g = stage_sprite->b = 128;
            else
                stage_sprite->r = stage_sprite->g = stage_sprite->b = 64;
            stage_sprite->u = index < 20 ? 0 : 104;
            stage_sprite->x = -62;
            stage_sprite->y = row * 35 - 50;
            stage_sprite->v = index % 20 * 12;
            DrawSprite(stage_sprite, 1);
            MenuFontSprite->g = MenuFontSprite->b = MenuFontSprite->r;
            record = &SaveState->records[character][first + row];
            RecordImageLayout[row + 3].flags.bits = MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP;
            RecordImageLayout[row + 3].frame = record->rank;
            sprintf(message, RecordTimeFormat, record->time_tenths / 600,
                    record->time_tenths % 600 / 10, record->time_tenths % 10);
            if (record->time_tenths == MISSION_RECORD_UNCLEARED)
                strcpy(message, "00:00.0");
            DrawRecordNumbers(message, -25, RecordImageLayout[row + 3].y - 8);
            SetMenuFontMode(0);
            sprintf(message, "%d", record->score);
            DrawRecordNumbers(message, 40, RecordImageLayout[row + 3].y - 8);
            sprintf(message, "%d", record->stealth_kills);
            DrawRecordNumbers(message, 105, RecordImageLayout[row + 3].y - 8);
        }
        /* Arrow visibility is narrowed to a signed byte before the layout store. */
        if (first > 0) {
            signed char up_flags = MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP;
            RecordImageLayout[1].flags.bits = up_flags;
        } else
            RecordImageLayout[1].flags.bits = 0;
        {
            signed char down_flags;

            RecordImageLayout[2].flags.bits = down_flags =
                RecordStageOrder[character][first + MENU_RECORD_VISIBLE_ROWS] != MENU_RECORD_STAGE_END &&
                SaveState->records[character][first + MENU_RECORD_VISIBLE_ROWS].time_tenths
                ? MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP : 0;
        }
        DrawMenuImageLayout(RecordImageLayout);
        DrawMenuButtonPrompts(MENU_PROMPT_CROSS_FINISH, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        PresentFrame(0);
    }
    ClearMenuScreen(0);
    FreeBackground(MenuBackground);
    MenuBackground = 0;
    DrawRecordNumbers(0, 0, 0);
    vfree(stage_sprite);
}
