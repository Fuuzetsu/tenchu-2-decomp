#include "audio.h"
#include "file.h"
#include "memory.h"
#include "menu.h"
#include "pad.h"
#include "save_state.h"
#include "system.h"

void LoadMenuSound(short mode, short unused)
{
    VabHdr *header;
    int header_size;

    SetMasterVolume(0);
    SetSoundReverb(0);
    SetSoundEffectVolume(0);
    if (SoundBankData) {
        SsVabClose(SoundEffectBank);
        SoundBankData = vfree(SoundBankData);
    }
    if (SaveState->mono_sound == 0)
        SsSetStereo();
    else
        SsSetMono();
    if (mode < 0)
        return;

    header = LoadFile(MenuSoundBankPath);
    SoundEffectBank = SsVabOpenHead((unsigned char *)header, -1);
    if (SoundEffectBank == -1)
        SystemOut(NoSoundBankBufferMessage);
    header_size = header->ps * VAB_TONE_BYTES_PER_PROGRAM + VAB_FIXED_METADATA_SIZE;
    SsVabTransBody((unsigned char *)header + header_size, SoundEffectBank);
    SsVabTransCompleted(1);
    SoundBankData = vmemoryGC(vrealloc(header, header_size));
    VSync(60);
    SetMasterVolume(-1);
    SetSoundEffectVolume(-1);
}
