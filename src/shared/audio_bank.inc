#include "audio.h"
#include "file.h"
#include "memory.h"
#include "save_state.h"
#include "system.h"

int sprintf(char *destination, const char *format, ...);
int VSync(int mode);

void LoadMissionSound(short character, short map)
{
    char path[256];
    VabHdr *header;
    int header_size;

    SetMasterVolume(0);
    SetSoundEffectVolume(0);
    SetSoundReverb(0);
    if (SoundBankData) {
        SsVabClose(SoundEffectBank);
        SoundBankData = vfree(SoundBankData);
    }
    if (SaveState->mono_sound == 0)
        SsSetStereo();
    else
        SsSetMono();
    if (character < 0)
        return;

    SoundEffectNote = SOUND_DEFAULT_NOTE;
    if (character == SOUND_BANK_MENU_CHARACTER)
        sprintf(path, MenuSoundBankFormat, MenuSoundBankDirectory);
    else
        sprintf(path, MissionSoundBankFormat, MissionSoundBankDirectory,
                SoundBankPrefixes[character], map);
    header = LoadFile(path);
    SoundEffectBank = SsVabOpenHead((unsigned char *)header, -1);
    if (SoundEffectBank == -1)
        SystemOut(NoSoundBankBufferMessage);
    header_size = header->ps * VAB_TONE_BYTES_PER_PROGRAM + VAB_FIXED_METADATA_SIZE;
    SsVabTransBody((unsigned char *)header + header_size, SoundEffectBank);
    SsVabTransCompleted(1);
    SoundBankData = vrealloc(header, header_size);

#ifdef CAMPAIGN_SOUND_REVERB
    switch ((short)(map - 1)) {
    case 0:
    case 18:
        SetSoundReverb(48);
        break;
    case 3:
    case 10:
    case 14:
    case 17:
    case 21:
        SetSoundReverb(32);
        break;
    case 4:
    case 5:
    case 8:
    case 9:
    case 12:
    case 15:
        SetSoundReverb(16);
        break;
    }
#endif
    VSync(30);
    SetMasterVolume(-1);
    SetSoundEffectVolume(-1);
}
