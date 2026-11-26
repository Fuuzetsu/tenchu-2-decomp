#include "trial_hud.h"

/* Preserve signed tick arithmetic and suppress only the first zero glyph. */
void DrawTrialClock(short x, short y, int ticks)
{
    int digits[7];
    unsigned char base_u, base_v;
    int i;

    TrialClockSprite.x = x;
    TrialClockSprite.y = y;
    digits[0] = ticks / (TRIAL_TICKS_PER_SECOND * 60 * 10) % 10;
    digits[1] = ticks / (TRIAL_TICKS_PER_SECOND * 60) % 10;
    digits[2] = 10;
    digits[3] = ticks / (TRIAL_TICKS_PER_SECOND * 10) % 6;
    digits[4] = ticks / TRIAL_TICKS_PER_SECOND % 10;
    digits[5] = 11;
    digits[6] = ticks / (TRIAL_TICKS_PER_SECOND / 10) % 10;
    base_u = TrialClockSprite.u;
    base_v = TrialClockSprite.v;
    if (!digits[0]) {
        TrialClockSprite.x = x + 12;
        i = 1;
    } else {
        i = 0;
    }
    for (; i < 7; i++) {
        TrialClockSprite.v = base_v + digits[i] * TrialClockSprite.h;
        DrawSprite(&TrialClockSprite, 1);
        TrialClockSprite.x += 12;
    }
    TrialClockSprite.u = base_u;
    TrialClockSprite.v = base_v;
}
