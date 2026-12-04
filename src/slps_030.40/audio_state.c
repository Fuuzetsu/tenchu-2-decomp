#include "audio.h"

VabHdr *SoundBankData = 0;
short SoundEffectNote = SOUND_DEFAULT_NOTE;
/* Standalone playback advances this ring index, then adds the first voice. */
short NextSoundVoice = -1;
