#include "audio.h"
#include "actor_control.h"

int rand(void);

enum {
    AMBIENT_BASE_SOUND = 42,
    AMBIENT_VARIANT_FIRST_SOUND = 43,
    AMBIENT_RARE_VARIANT_SOUND = 47
};

void UpdateAmbientSound(void)
{
    short saved_voice = NextSoundVoice;
    short interval = AmbientSoundIntervals[CurrentMap];
    int sound;

    if (interval == 0)
        return;
    if (interval > 0) {
        if (GameTick - AmbientBaseTick <= 0 || GameTick - AmbientBaseTick >= interval) {
            AmbientBaseTick = GameTick;
            interval = 0;
        }
    } else if (GameTick % 30 == 0 && rand() % 10 == 0)
        interval = 0;
    if (interval == 0) {
        NextSoundVoice = AmbientBaseVoice = 1 - AmbientBaseVoice;
        PlaySoundEffect(AMBIENT_BASE_SOUND, 127);
    } else if (rand() % 300 == 0) {
        NextSoundVoice = (AmbientVariantVoice = 1 - AmbientVariantVoice) + 2;
        if (CurrentMap == 21 || CurrentMap == 23) {
            if (rand() % 3 == 0) {
                sound = AMBIENT_RARE_VARIANT_SOUND;
                goto play_variant;
            }
        } else
            SoundEffectNote -= rand() % 4;
        sound = (rand() & 1) + AMBIENT_VARIANT_FIRST_SOUND;
play_variant:
        PlaySoundEffect(sound, 63);
        /* The variant resets the note to its default, not a saved prior note. */
        SoundEffectNote = SOUND_DEFAULT_NOTE;
    }
    NextSoundVoice = saved_voice;
}
