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
    int character, selected, first;
    int row, mission, y, name_index, stage;
    MenuImageLayout *layout;
    MissionRecord *record;

    DrawRecordNumbers(0, 0, 0);
    character = selected = first = 0;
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
            int previous_character = character;
            int previous_selection = selected;

            if (MenuInput == PAD_LEFT) {
                selected = first = 0;
                character = (character + 2) % 3;
                if (!(SaveState->game_flags & GAME_FLAG_TATSUMARU_UNLOCKED) && character == 2)
                    character = 1;
            } else if (MenuInput == PAD_RIGHT) {
                selected = first = 0;
                character = (character + 1) % 3;
                if (!(SaveState->game_flags & GAME_FLAG_TATSUMARU_UNLOCKED) && character == 2)
                    character = 0;
            } else if (MenuInput == PAD_UP && selected > 0) {
                selected--;
                if (selected < first)
                    first = selected;
            } else if (MenuInput == PAD_DOWN && selected < 10 &&
                       SaveState->records[character][selected + 1].time_tenths &&
                       RecordStageOrder[character][selected + 1] != 255) {
                selected++;
                if (selected > first + 3)
                    first = selected - 3;
            } else if (MenuInput == MENU_BUTTON_CANCEL) {
                PlaySoundEffect(2, 127);
                MenuFade = -8;
            }
            if (previous_character != character) {
                RecordImageLayout[0].frame = character;
                PlaySoundEffect(4, 127);
            } else if (previous_selection != selected)
                PlaySoundEffect(4, 127);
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

        for (row = 0, mission = first, y = -50; row < 4; row++, mission++, y += 35) {
            layout = &RecordImageLayout[row + 3];
            if (mission >= 11 || RecordStageOrder[character][mission] == 255)
                continue;
            for (name_index = 0; name_index < MenuStageCount; name_index++)
                if (RecordStageOrder[character][mission] == MenuStageIds[name_index])
                    break;
            sprite = MenuFontSprite;
            if (mission == selected)
                sprite->b = 32;
            else
                sprite->b = sprite->r;
            sprite->g = sprite->b;
            if (SaveState->records[character][mission].time_tenths == 0) {
                layout->flags = 0;
                continue;
            }
            /* The original formats the name here without drawing that string. */
            sprintf(message, RecordNameFormat, MenuStageNames[name_index]);
            stage = RecordStageOrder[character][mission];
            stage_sprite->r = stage_sprite->g = stage_sprite->b =
                (unsigned char)(mission == selected ? 128 : 64);
            stage_sprite->u = stage < 20 ? 0 : 104;
            stage_sprite->x = -62;
            stage_sprite->y = y;
            stage_sprite->v = stage % 20 * 12;
            DrawSprite(stage_sprite, 1);
            MenuFontSprite->g = MenuFontSprite->b = MenuFontSprite->r;
            layout->flags = MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP;
            record = &SaveState->records[character][mission];
            layout->frame = record->rank;
            sprintf(message, RecordTimeFormat, record->time_tenths / 600,
                    record->time_tenths % 600 / 10, record->time_tenths % 10);
            if (record->time_tenths == MISSION_RECORD_UNCLEARED)
                strcpy(message, "00:00.0");
            DrawRecordNumbers(message, -25, layout->y - 8);
            SetMenuFontMode(0);
            sprintf(message, RecordNumberFormat, record->score);
            DrawRecordNumbers(message, 40, layout->y - 8);
            sprintf(message, RecordNumberFormat, record->stealth_kills);
            DrawRecordNumbers(message, 105, layout->y - 8);
        }
        RecordImageLayout[1].flags = first > 0 ? MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP : 0;
        RecordImageLayout[2].flags =
            RecordStageOrder[character][first + 4] != 255 &&
            SaveState->records[character][first + 4].time_tenths
            ? MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP : 0;
        DrawMenuImageLayout(RecordImageLayout);
        DrawMenuButtonPrompts(0x82, -1, -1);
        PresentFrame(0);
    }
    ClearMenuScreen(0);
    FreeBackground(MenuBackground);
    MenuBackground = 0;
    DrawRecordNumbers(0, 0, 0);
    vfree(stage_sprite);
}
