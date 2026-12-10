#include "audio.h"
#include "file.h"
#include "memory.h"
#include "menu.h"
#include "pad.h"

/* The seven per-option glow counters survive visits to child screens. Input
 * and fade state are shared with those screens, including their exit frames. */

void *memset(void *destination, int value, unsigned int size);
int rand(void);
extern XaTrack MenuMusicTracks[];

void RunOptionsMenu(void)
{
    short selected = MENU_OPTION_RECORDS;
    short glow[MENU_OPTION_COUNT];
    short index;
    int slide_x, label_index;
    MenuImageLayout *sliding_label;
    GsSPRITE *sprite, *shadow;

    memset(glow, 0, sizeof(glow));
    SetMenuImageArchive(LoadFile(OptionsImageArchivePath));
    DrawMenuButtonPrompts(MENU_PROMPT_RELEASE, 0, 0);
    DrawMenuButtonPrompts(MENU_PROMPT_PRELOAD, 0, 0);
    SelectMenuFont(1);
    OptionsFontData = LoadFile(OptionsFontPath);
    OptionsLargeFontData = LoadFile(OptionsLargeFontPath);
    LoadXaArchive(MenuMusicPath, MenuMusicTracks);
    PlayXaTrack(3);
    while (XaPlaybackState != XA_PLAYING)
        VSync(0);

    for (;;) {
        MenuSelection = selected;
        MenuFade = 240;
        GetMenuSprite(3)->attribute |= 0x50000000;
        GetMenuSprite(4)->attribute |= 0x50000000;
        sprite = GetMenuSprite(1);
        sprite->r = 48;
        sprite->g = 48;
        sprite->b = 160;
        sprite->attribute |= 0x40000000;
        for (;;) {
            MenuPreviousInput = MenuInput;
            MenuInput = ReadPadPorts();
            if (MenuPreviousInput == 0 && MenuFade == 0) {
                /* Keep the old selection for the navigation sound. */
                index = MenuSelection;
                if (MenuInput == PAD_UP && MenuSelection != MENU_OPTION_RECORDS &&
                    MenuSelection != MENU_OPTION_CONTROLS)
                    MenuSelection--;
                else if (MenuInput == PAD_DOWN && MenuSelection != MENU_OPTION_VOLUME &&
                         MenuSelection != MENU_OPTION_SAVE)
                    MenuSelection++;
                else if (MenuInput == PAD_RIGHT && MenuSelection < MENU_OPTION_CONTROLS)
                    MenuSelection = MenuSelection == MENU_OPTION_VOLUME
                        ? MENU_OPTION_SAVE : MenuSelection + 4;
                /* The original return jump differs from the +4 above. */
                else if (MenuInput == PAD_LEFT && MenuSelection > MENU_OPTION_VOLUME)
                    MenuSelection -= 3;
                else if (MenuInput == MENU_BUTTON_CONFIRM) {
                    selected = MenuSelection;
                    MenuFade = -8;
                } else if (MenuInput == MENU_BUTTON_CANCEL) {
                    selected = -1;
                    MenuFade = -8;
                }
                if (index != MenuSelection)
                    PlaySoundEffect(64, 127);
                if (MenuFade != 0) {
                    PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                    goto fade;
                }
            } else {
fade:
                if (MenuFade > 0)
                    MenuFade -= 8;
                else if (MenuFade < 0) {
                    MenuFade -= 8;
                    if (MenuFade < -240)
                        break;
                }
                if (MenuFade)
                    ClearMenuScreen(MenuFade);
            }
            sprite = GetMenuSprite(3);
            shadow = GetMenuSprite(4);
            for (index = 0; index < MENU_OPTION_COUNT; index++) {
                if (index == MenuSelection) {
                    if (glow[index] < 20)
                        glow[index]++;
                } else if (glow[index])
                    glow[index]--;
                slide_x = 100 - glow[index];
                label_index = index + 14;
                sliding_label = &OptionsImageLayout[label_index];
                if (OptionsImageLayout[index].x < 0)
                    slide_x = -slide_x;
                sliding_label->x = slide_x;
                if (glow[index]) {
                    short center;
                    sprite->r = sprite->g = sprite->b = (glow[index] + rand() % 5) * 10;
                    center = glow[index] - 96;
                    if (OptionsImageLayout[index].x < 0) {
                        sprite->x = center;
                        sprite->attribute &= ~0x800000;
                    } else {
                        sprite->x = -center;
                        sprite->attribute |= 0x800000;
                    }
                    sprite->y = OptionsImageLayout[index].y + 5;
                    DrawSprite(sprite, 6);
                    if (glow[index] >= 10) {
                        shadow->attribute &= ~0x800000;
                        shadow->attribute |= sprite->attribute & 0x800000;
                        shadow->x = sprite->x;
                        shadow->y = sprite->y;
                        shadow->r = shadow->g = shadow->b = sprite->r >> 1;
                        DrawSprite(shadow, 4);
                    }
                }
            }
            DrawMenuImageLayout(OptionsImageLayout);
            sprite = GetMenuSprite(1);
            sprite = SliceMenuSpriteVertical(sprite, MENU_OPTION_COUNT,
                                             OptionsImageLayout[MenuSelection].frame);
            sprite->r = 160;
            sprite->g = 24;
            sprite->b = 0;
            sprite->attribute &= 0x8fffffff;
            sprite->x = OptionsImageLayout[MenuSelection].x;
            sprite->y = OptionsImageLayout[MenuSelection].y;
            DrawSprite(sprite, 1);
            DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_SELECT, MENU_PROMPT_CROSS_FINISH,
                                  MENU_PROMPT_NONE);
            PresentFrame(0);
        }
        ClearMenuScreen(0);
        if (selected < 0)
            break;
        switch (selected) {
        case MENU_OPTION_RECORDS: RunRecordsMenu(); break;
        case MENU_OPTION_DIFFICULTY: RunDifficultyMenu(); break;
        case MENU_OPTION_SOUND_MODE: RunSoundModeMenu(); break;
        case MENU_OPTION_VOLUME: RunVolumeMenu(); break;
        case MENU_OPTION_CONTROLS: RunControlTypeMenu(); break;
        case MENU_OPTION_VIBRATION: RunVibrationMenu(); break;
        case MENU_OPTION_SAVE: RunSaveOptionsMenu(); break;
        }
    }
    vfree(OptionsFontData);
    vfree(OptionsLargeFontData);
    SetMenuImageArchive(0);
    StopXaTrack();
}
