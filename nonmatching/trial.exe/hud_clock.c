#include "trial_hud.h"
#include "audio.h"

void DrawTrialClock(short x, short y, int ticks)
{
    int digits[7];
    unsigned char u, v;
    int i;

    TrialClockSprite.x = x;
    TrialClockSprite.y = y;
    digits[0] = ticks / 18000 % 10;
    digits[1] = ticks / 1800 % 10;
    digits[2] = 10;
    digits[3] = ticks / 300 % 6;
    digits[4] = ticks / 30 % 10;
    digits[5] = 11;
    digits[6] = ticks / 3 % 10;
    u = TrialClockSprite.u;
    v = TrialClockSprite.v;
    i = 0;
    if (!digits[0]) {
        TrialClockSprite.x = x + 12;
        i = 1;
    }
    for (; i < 7; i++) {
        TrialClockSprite.v = v + digits[i] * TrialClockSprite.h;
        DrawSprite(&TrialClockSprite, 1);
        TrialClockSprite.x += 12;
    }
    TrialClockSprite.u = u;
    TrialClockSprite.v = v;
}
