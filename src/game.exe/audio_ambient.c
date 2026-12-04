#include "audio.h"
#include "actor_control.h"

int rand(void);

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
        PlaySoundEffect(42, 127);
    } else if (rand() % 300 == 0) {
        NextSoundVoice = (AmbientVariantVoice = 1 - AmbientVariantVoice) + 2;
        if (CurrentMap == 21 || CurrentMap == 23) {
            if (rand() % 3 == 0) {
                sound = 47;
                goto play_variant;
            }
        } else
            SoundEffectNote -= rand() % 4;
        sound = (rand() & 1) + 43;
play_variant:
        PlaySoundEffect(sound, 63);
        SoundEffectNote = SOUND_DEFAULT_NOTE;
    }
    NextSoundVoice = saved_voice;
}
