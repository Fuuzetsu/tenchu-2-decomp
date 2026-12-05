#include "audio.h"
#include "geometry.h"

int abs(int value);

int PlaySoundEffect(int sound, int volume_and_pan)
{
    int pan_angle;
    struct { int total, attenuation, left, right; } levels;

    NextSoundVoice = (NextSoundVoice + 1) % SOUND_EFFECT_VOICE_COUNT;
    pan_angle = volume_and_pan >> SOUND_PAN_SHIFT;
    levels.total = ((volume_and_pan & SOUND_MAX_VOLUME) * SoundEffectLevel) >>
        SOUND_VOLUME_SHIFT;
    levels.attenuation = abs((rsin(pan_angle) * levels.total) >> SOUND_SINE_SHIFT);
    if (pan_angle & SOUND_PAN_LEFT_HALF) {
        levels.left = levels.total;
        levels.right = levels.total - levels.attenuation;
    } else {
        levels.right = levels.total;
        levels.left = levels.total - levels.attenuation;
    }
    /* Unlike GAME/TRIAL, this path neither masks the program nor filters
     * negative sound IDs. Its voice index advances before the key-on call. */
    return SsUtKeyOnV(NextSoundVoice + SOUND_FIRST_EFFECT_VOICE, SoundEffectBank,
                        (short)(sound >> SOUND_PROGRAM_SHIFT),
                        sound & SOUND_TONE_MASK, SoundEffectNote, 0,
                        levels.left, levels.right);
}
