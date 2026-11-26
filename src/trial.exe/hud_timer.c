#include "trial_hud.h"

void DrawTrialMissionTimer(void)
{
    int ticks = TrialElapsedTicks;

    TrialDisplayedTicks = ticks;
    if (TrialMissionHeaderData.time_limit_seconds > 0) {
        DrawSprite(&TrialTimeLimitSprite, 1);
        /* Both values are reread after submitting the label. */
        ticks = TrialMissionHeaderData.time_limit_seconds * TRIAL_TICKS_PER_SECOND - TrialDisplayedTicks;
        if (ticks < 0)
            ticks = 0;
    } else if (ticks > TRIAL_TICKS_PER_SECOND * 60 * 60 - 1)
        ticks = TRIAL_TICKS_PER_SECOND * 60 * 60 - 1;
    DrawTrialClock(-36, -100, ticks);
    if (TrialMissionFlags & TRIAL_MISSION_REQUIRE_STEALTH)
        DrawSprite(&TrialObjectiveSprite, 1);
    DrawTrialTimeNotice();
}
