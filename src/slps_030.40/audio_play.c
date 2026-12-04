#include "audio.h"
#include "geometry.h"

int abs(int value);

int PlaySoundEffect(int sound, int parameters)
{
    int pan_angle;
    struct { int total, attenuation, left, right; } levels;

    NextSoundVoice = (NextSoundVoice + 1) % SOUND_EFFECT_VOICE_COUNT;
    pan_angle = parameters >> 8;
    levels.total = ((parameters & 127) * SoundEffectLevel) >> 7;
    levels.attenuation = abs((rsin(pan_angle) * levels.total) >> 12);
    if (pan_angle & 2048) {
        levels.left = levels.total;
        levels.right = levels.total - levels.attenuation;
    } else {
        levels.right = levels.total;
        levels.left = levels.total - levels.attenuation;
    }
    return SsUtKeyOnV(NextSoundVoice + SOUND_FIRST_EFFECT_VOICE, SoundEffectBank, (short)(sound >> 4),
                        sound & 15, SoundEffectNote, 0, levels.left, levels.right);
}
