#include "trial_hud.h"
#include "audio.h"

void DrawTrialTimeNotice(void)
{
    if (TrialTimeNoticeTicks > 0) {
        TrialTimeNoticeTicks--;
        if (TrialTimeNoticeTicks >= 120)
            TrialTimeNoticeSprite.scalex = TrialTimeNoticeSprite.scaley =
                ((unsigned short)TrialTimeNoticeTicks - 120) * 1024 + 4096;
        else if (TrialTimeNoticeTicks < 64)
            TrialTimeNoticeSprite.r = TrialTimeNoticeSprite.g = TrialTimeNoticeSprite.b =
                (unsigned char)TrialTimeNoticeTicks * 2;
        DrawSprite(&TrialTimeNoticeSprite, 1);
    }
}
