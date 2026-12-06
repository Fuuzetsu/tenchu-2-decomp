#include "trial_hud.h"
#include "audio.h"

void ShowTrialTimeNotice(short event)
{
    /* Countdown notices occupy the second group of four atlas rows. The
     * caller's signed event is used directly, without range validation. */
    if (TrialMissionHeaderData.time_limit_seconds > 0)
        TrialTimeNoticeSprite.v = TrialTimeNoticeTemplate.v + ((event << TRIAL_NOTICE_ROW_SHIFT) +
            TRIAL_NOTICE_COUNTDOWN_ROW * TRIAL_NOTICE_ROW_HEIGHT);
    else
        TrialTimeNoticeSprite.v = TrialTimeNoticeTemplate.v + (event << TRIAL_NOTICE_ROW_SHIFT);
    TrialTimeNoticeSprite.r = TrialTimeNoticeSprite.g =
        TrialTimeNoticeSprite.b = TEXTURE_NEUTRAL_COLOR;
    TrialTimeNoticeTicks = TRIAL_NOTICE_DURATION;
    PlaySoundEffect(1, 127);
}
