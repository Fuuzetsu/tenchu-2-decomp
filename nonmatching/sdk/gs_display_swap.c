#include "sdk_display.h"

void GsSwapDispBuff(void)
{
    unsigned long epoch;

    GsDISPENV.disp.x = SdkDisplayX[PSDIDX];
    GsDISPENV.disp.y = SdkDisplayY[PSDIDX];
    PutDispEnv(&GsDISPENV);
    SetDispMask(1);
    epoch = PSDCNT + 1;
    PSDCNT = epoch;
    if (epoch == 0)
        epoch = 1;
    PSDCNT = epoch;
    PSDIDX = !PSDIDX;
    GsSetDrawBuffClip();
    GsSetDrawBuffOffset();
}
