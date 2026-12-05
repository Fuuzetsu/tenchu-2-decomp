#include "story_resource.h"
#include "audio.h"
#include "effect.h"
#include "memory.h"
#include "sequence.h"

void FreeStoryScene(void)
{
    StopXaTrack();
    GsSetProjection(300);
    LoadMissionSound(SOUND_BANK_UNLOAD, -1);
    FreeMap();
    ClearMapEffects(CurrentMap);
    ResetEffectSystem(CurrentMap);
    LastAllocation = 0;
}
