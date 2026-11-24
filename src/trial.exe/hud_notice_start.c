#include "trial_hud.h"
#include "audio.h"

void ShowTrialTimeNotice(short event)
{
    if (TrialMissionHeaderData.time_limit_seconds > 0)
        TrialTimeNoticeSprite.v = TrialTimeNoticeTemplate.v + ((event << 4) + 64);
    else
        TrialTimeNoticeSprite.v = TrialTimeNoticeTemplate.v + (event << 4);
    TrialTimeNoticeSprite.r = TrialTimeNoticeSprite.g = TrialTimeNoticeSprite.b = 128;
    TrialTimeNoticeTicks = 128;
    PlaySoundEffect(1, 127);
}
