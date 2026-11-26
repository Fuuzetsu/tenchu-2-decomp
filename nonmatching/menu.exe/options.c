#include "audio.h"
#include "file.h"
#include "memory.h"
#include "menu.h"
#include "pad.h"

/* Complete 1804-byte controller; 27 register/scheduling words remain different. */

void *memset(void *destination, int value, unsigned int size);
int rand(void);
extern XaTrack MenuMusicTracks[];

void RunOptionsMenu(void)
{
    short selected = MENU_OPTION_RECORDS;
    short glow[MENU_OPTION_COUNT];
    short previous, i;
    int x;
    GsSPRITE *sprite, *shadow;

    memset(glow, 0, sizeof(glow));
    SetMenuImageArchive(LoadFile(OptionsImageArchivePath));
    DrawMenuButtonPrompts(-1, 0, 0);
    DrawMenuButtonPrompts(-2, 0, 0);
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
                previous = MenuSelection;
                if (MenuInput == PAD_UP && MenuSelection != 0 && MenuSelection != 4)
                    MenuSelection--;
                else if (MenuInput == PAD_DOWN && MenuSelection != 3 && MenuSelection != 6)
                    MenuSelection++;
                else if (MenuInput == PAD_RIGHT && MenuSelection < 4)
                    MenuSelection = MenuSelection == 3 ? 6 : MenuSelection + 4;
                else if (MenuInput == PAD_LEFT && MenuSelection > 3)
                    MenuSelection -= 3;
                else if (MenuInput == MENU_BUTTON_CONFIRM) {
                    selected = MenuSelection;
                    MenuFade = -8;
                } else if (MenuInput == MENU_BUTTON_CANCEL) {
                    selected = -1;
                    MenuFade = -8;
                }
                if (previous != MenuSelection)
                    PlaySoundEffect(64, 127);
                if (MenuFade != 0) {
                    PlaySoundEffect(2, 127);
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
            for (i = 0; i < MENU_OPTION_COUNT; i++) {
                if (i == MenuSelection) {
                    if (glow[i] < 20)
                        glow[i]++;
                } else if (glow[i])
                    glow[i]--;
                x = 100 - glow[i];
                if (OptionsImageLayout[i].x < 0)
                    x = -x;
                OptionsImageLayout[i + 14].x = x;
                if (glow[i]) {
                    short center;
                    sprite->r = sprite->g = sprite->b = (glow[i] + rand() % 5) * 10;
                    center = glow[i] - 96;
                    if (OptionsImageLayout[i].x < 0) {
                        sprite->x = center;
                        sprite->attribute &= ~0x800000;
                    } else {
                        sprite->x = -center;
                        sprite->attribute |= 0x800000;
                    }
                    sprite->y = OptionsImageLayout[i].y + 5;
                    DrawSprite(sprite, 6);
                    if (glow[i] >= 10) {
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
            sprite = SliceMenuSpriteVertical(sprite, 7,
                                             OptionsImageLayout[MenuSelection].frame);
            sprite->r = 160;
            sprite->g = 24;
            sprite->b = 0;
            sprite->attribute &= 0x8fffffff;
            sprite->x = OptionsImageLayout[MenuSelection].x;
            sprite->y = OptionsImageLayout[MenuSelection].y;
            DrawSprite(sprite, 1);
            DrawMenuButtonPrompts(1, 0x82, -1);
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
