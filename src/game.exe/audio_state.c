#include "audio.h"

VabHdr *SoundBankData = 0;
short SoundEffectNote = SOUND_DEFAULT_NOTE;
/* GAME/TRIAL pass this absolute voice number to SsUtKeyOnV. */
short NextSoundVoice = SOUND_FIRST_EFFECT_VOICE;
