#include "sdk_display.h"

void GsSetDrawBuffOffset(void)
{
    int x, y;

    if (PSDGPU) {
        GsORGOFSY = GsORGOFSX = 0;
        GsDRAWENV.ofs[0] = SdkScreenPosition[0] + SdkDisplayX[PSDIDX];
        GsDRAWENV.ofs[1] = SdkScreenPosition[1] + SdkDisplayY[PSDIDX];
        PutDrawEnv(&GsDRAWENV);
    } else {
        x = SdkScreenPosition[0] + SdkDisplayX[PSDIDX ? 0 : 1];
        y = SdkScreenPosition[1] + SdkDisplayY[PSDIDX ? 0 : 1];
        SetGeomOffset(x, y);
        GsORGOFSX = x;
        GsORGOFSY = y;
    }
}
