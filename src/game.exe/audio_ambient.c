#include "audio.h"
#include "actor_control.h"

int rand(void);

enum {
    AMBIENT_BASE_SOUND = 42,
    AMBIENT_VARIANT_FIRST_SOUND = 43,
    AMBIENT_RARE_VARIANT_SOUND = 47,
    AMBIENT_RANDOM_POLL_TICKS = 30,
    AMBIENT_BASE_CHANCE = 10,
    AMBIENT_VARIANT_CHANCE = 300,
    AMBIENT_RARE_VARIANT_CHANCE = 3,
    AMBIENT_VARIANT_FIRST_VOICE = 2,
    AMBIENT_VARIANT_VOLUME = 63,
    AMBIENT_NOTE_VARIATION = 4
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
    } else if (GameTick % AMBIENT_RANDOM_POLL_TICKS == 0 &&
               rand() % AMBIENT_BASE_CHANCE == 0)
        interval = 0;
    if (interval == 0) {
        NextSoundVoice = AmbientBaseVoice = 1 - AmbientBaseVoice;
        PlaySoundEffect(AMBIENT_BASE_SOUND, SOUND_MAX_VOLUME);
    } else if (rand() % AMBIENT_VARIANT_CHANCE == 0) {
        NextSoundVoice = (AmbientVariantVoice = 1 - AmbientVariantVoice) +
            AMBIENT_VARIANT_FIRST_VOICE;
        if (CurrentMap == GAME_MAP_SEA_BATTLE || CurrentMap == GAME_MAP_FINAL_DAWN) {
            if (rand() % AMBIENT_RARE_VARIANT_CHANCE == 0) {
                sound = AMBIENT_RARE_VARIANT_SOUND;
                goto play_variant;
            }
        } else
            SoundEffectNote -= rand() % AMBIENT_NOTE_VARIATION;
        sound = (rand() & 1) + AMBIENT_VARIANT_FIRST_SOUND;
play_variant:
        PlaySoundEffect(sound, AMBIENT_VARIANT_VOLUME);
        /* The variant resets the note to its default, not a saved prior note. */
        SoundEffectNote = SOUND_DEFAULT_NOTE;
    }
    NextSoundVoice = saved_voice;
}
