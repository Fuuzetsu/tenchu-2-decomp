#include "trial_hud.h"

/* Only the opening zoom writes scale; the later color fade retains it. */
void DrawTrialTimeNotice(void)
{
    if (TrialTimeNoticeTicks > 0) {
        TrialTimeNoticeTicks--;
        if (TrialTimeNoticeTicks >= TRIAL_NOTICE_ZOOM_END)
            TrialTimeNoticeSprite.scalex = TrialTimeNoticeSprite.scaley =
                ((unsigned short)TrialTimeNoticeTicks - TRIAL_NOTICE_ZOOM_END) * 1024 +
                SPRITE_UNIT_SCALE;
        else if (TrialTimeNoticeTicks < TRIAL_NOTICE_FADE_START)
            TrialTimeNoticeSprite.r = TrialTimeNoticeSprite.g = TrialTimeNoticeSprite.b =
                (unsigned char)TrialTimeNoticeTicks * 2;
        DrawSprite(&TrialTimeNoticeSprite, 1);
    }
}
