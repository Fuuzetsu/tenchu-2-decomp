#include "audio.h"
#include "menu.h"
#include "pad.h"
#include "save_state.h"
#include "screen_effect.h"

/* Rows alternate sample selection and a live slider, first music then effects.
 * Slider/save conversion truncates in each direction; unchanged values can
 * therefore round down on confirmation. Held left/right repeats every frame. */
void RunVolumeMenu(void)
{
    int preview_track = 3;
    int previous, value;

    MenuSelection = MENU_VOLUME_MUSIC_SAMPLE;
    MenuFade = 240;
    VolumeImageLayout[9].frame = VolumeImageLayout[10].frame = 0;
    VolumeImageLayout[5].x = SaveState->music_volume * 150 / 127 - 65;
    VolumeImageLayout[6].x = SaveState->effects_volume * 150 / 127 - 65;
    for (;;) {
        MenuPreviousInput = MenuInput;
        MenuInput = ReadPadPorts();
        if (MenuFade) {
            MenuInput = 0;
            MenuPreviousInput = 0;
        }
        if ((MenuSelection & 1) && (MenuInput == PAD_RIGHT || MenuInput == PAD_LEFT)) {
            value = VolumeImageLayout[MenuSelection / 2 + 5].x;
            if (MenuInput == PAD_LEFT && value > -65)
                value -= 2;
            else if (MenuInput == PAD_RIGHT && value < 85)
                value += 2;
            VolumeImageLayout[MenuSelection / 2 + 5].x = value;
            value = (value + 65) * 127 / 150;
            if (MenuSelection == MENU_VOLUME_MUSIC_LEVEL)
                SetXaVolume(value);
            else {
                SetSoundEffectVolume(value);
                if (GameTick % 20 == 0 || MenuPreviousInput == 0) {
                    PlaySoundEffect(1, 127);
                    GameTick = 0;
                }
            }
            goto fade;
        }
        if (MenuPreviousInput == 0 && MenuFade == 0) {
            previous = MenuSelection;
            if (MenuInput == PAD_UP && MenuSelection != MENU_VOLUME_MUSIC_SAMPLE)
                MenuSelection--;
            else if (MenuInput == PAD_DOWN && MenuSelection != MENU_VOLUME_EFFECT_LEVEL)
                MenuSelection++;
            else if (MenuInput == MENU_BUTTON_CANCEL) {
                SetXaVolume(SaveState->music_volume);
                SetSoundEffectVolume(SaveState->effects_volume);
                MenuFade = -8;
            } else if (MenuInput == MENU_BUTTON_CONFIRM) {
                MenuFade = -8;
                SaveState->music_volume = (VolumeImageLayout[5].x + 65) * 127 / 150;
                SaveState->effects_volume = (VolumeImageLayout[6].x + 65) * 127 / 150;
            } else if (!(MenuSelection & 1)) {
                value = VolumeImageLayout[MenuSelection / 2 + 9].frame;
                if (MenuInput == PAD_LEFT)
                    value = (value + 9) % 10;
                else if (MenuInput == PAD_RIGHT)
                    value = (value + 1) % 10;
                if (VolumeImageLayout[MenuSelection / 2 + 9].frame != value) {
                    VolumeImageLayout[MenuSelection / 2 + 9].frame = value;
                    previous = -1;
                } else if (MenuInput == MENU_BUTTON_START) {
                    if (MenuSelection == MENU_VOLUME_MUSIC_SAMPLE) {
                        PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                        SetXaVolume(0);
                        StopXaTrack();
                        preview_track = MenuVolumeMusicTracks[value];
                        PlayXaTrack(preview_track);
                        SetXaVolume((VolumeImageLayout[5].x + 65) * 127 / 150);
                    } else
                        PlaySoundEffect(MenuVolumeSoundEffects[value], 127);
                }
            }
            if (previous != MenuSelection)
                PlaySoundEffect(MENU_SOUND_CURSOR, 127);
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
        VolumeImageLayout[4].y = VolumeImageLayout[MenuSelection].y;
        DrawMenuImageLayout(VolumeImageLayout);
        DrawMenuButtonPrompts(MENU_PROMPT_START_BEGIN, MENU_PROMPT_CIRCLE_CONFIRM,
                              MENU_PROMPT_CROSS_CANCEL);
        PresentFrame(0);
    }
    ClearMenuScreen(0);
    if (preview_track != 3) {
        SetXaVolume(0);
        StopXaTrack();
        PlayXaTrack(3);
        while (XaPlaybackState != XA_PLAYING)
            VSync(0);
    }
}
