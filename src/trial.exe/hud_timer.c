#include "trial_hud.h"
#include "audio.h"

void DrawTrialMissionTimer(void)
{
    int ticks = TrialElapsedTicks;

    TrialDisplayedTicks = ticks;
    if (TrialMissionHeaderData.time_limit_seconds > 0) {
        DrawSprite(&TrialTimeLimitSprite, 1);
        ticks = TrialMissionHeaderData.time_limit_seconds * 30 - TrialDisplayedTicks;
        if (ticks < 0)
            ticks = 0;
    } else if (ticks > 107999)
        ticks = 107999;
    DrawTrialClock(-36, -100, ticks);
    if (TrialMissionFlags & 16)
        DrawSprite(&TrialObjectiveSprite, 1);
    DrawTrialTimeNotice();
}
