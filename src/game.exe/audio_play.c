#include "actor_control.h"
#include "audio.h"

int abs(int value);

int PlaySoundEffect(int sound, int parameters)
{
    int program = (sound >> 4) & 15;
    int value;
    struct { int total, attenuation, left, right; } levels;

    if (sound < 0)
    {
        SsUtAllKeyOff(0);
        return -1;
    }
    if (program >= 5 && (sound & 15) < 10 && (sound & 15) >= 6 &&
        GameTick - SoundProgramTicks[program] < 30)
        return -1;

    value = parameters >> 8;
    levels.total = ((parameters & 127) * SoundEffectLevel) >> 7;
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
    value = SsUtKeyOnV(NextSoundVoice, SoundEffectBank, program, sound & 15,
                        SoundEffectNote, 0, levels.left, levels.right);
    NextSoundVoice++;
    if (NextSoundVoice >= SOUND_EFFECT_VOICE_LIMIT)
        NextSoundVoice = SOUND_FIRST_EFFECT_VOICE;
    SoundProgramTicks[program] = GameTick;
    return (short)value;
}
