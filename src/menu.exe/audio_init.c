#include "audio.h"
#include "menu.h"
#include "system.h"

void InitAudioSystem(void)
{
    SsInit();
    SetMasterVolume(0);
    SsSetTickMode(1);
    SsSetStereo();
    SsStart();
    SsUtSetReverbType(2);
    SsUtSetReverbDepth(32, 32);
    LoadMenuSound(SOUND_BANK_UNLOAD, -1);
    RegisterCleanupCallback(ShutdownAudioSystem);
}

void ShutdownAudioSystem(void)
{
    LoadMenuSound(SOUND_BANK_UNLOAD, -1);
    SsEnd();
    SsQuit();
}
