#include "actor_control.h"
#include "audio.h"

int abs(int value);

enum {
    RETRIGGER_FIRST_PROGRAM = 5,
    RETRIGGER_FIRST_TONE = 6,
    RETRIGGER_END_TONE = 10,
    RETRIGGER_DELAY_TICKS = 30
};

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
    if (program >= RETRIGGER_FIRST_PROGRAM &&
        (sound & SOUND_TONE_MASK) < RETRIGGER_END_TONE &&
        (sound & SOUND_TONE_MASK) >= RETRIGGER_FIRST_TONE &&
        GameTick - SoundProgramTicks[program] < RETRIGGER_DELAY_TICKS)
        return -1;

    value = volume_and_pan >> SOUND_PAN_SHIFT;
    levels.total = ((volume_and_pan & SOUND_MAX_VOLUME) * SoundEffectLevel) >>
        SOUND_VOLUME_SHIFT;
    levels.attenuation = abs((rsin(value) * levels.total) >> SOUND_SINE_SHIFT);
    if (value & SOUND_PAN_LEFT_HALF)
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
