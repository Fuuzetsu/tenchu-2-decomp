#include "actor_control.h"
#include "audio.h"

int abs(int value);

int PlaySoundEffect(int sound, int volume_and_pan)
{
    int program = (sound >> SOUND_PROGRAM_SHIFT) & (SOUND_PROGRAM_COUNT - 1);
    int value;
    struct { int total, attenuation, left, right; } levels;

    if (sound < 0)
    {
        SsUtAllKeyOff(0);
        return -1;
    }
    /* Only tones 6..9 in programs 5..15 have the shared retrigger delay. */
    if (program >= 5 && (sound & SOUND_TONE_MASK) < 10 && (sound & SOUND_TONE_MASK) >= 6 &&
        GameTick - SoundProgramTicks[program] < 30)
        return -1;

    value = volume_and_pan >> 8;
    levels.total = ((volume_and_pan & 127) * SoundEffectLevel) >> 7;
    levels.attenuation = abs((rsin(value) * levels.total) >> 12);
    if (value & 2048)
    {
        levels.left = levels.total;
        levels.right = levels.total - levels.attenuation;
    }
    else
    {
        levels.right = levels.total;
        levels.left = levels.total - levels.attenuation;
    }
    value = SsUtKeyOnV(NextSoundVoice, SoundEffectBank, program, sound & SOUND_TONE_MASK,
                        SoundEffectNote, 0, levels.left, levels.right);
    NextSoundVoice++;
    if (NextSoundVoice >= SOUND_EFFECT_VOICE_LIMIT)
        NextSoundVoice = SOUND_FIRST_EFFECT_VOICE;
    SoundProgramTicks[program] = GameTick;
    return (short)value;
}
