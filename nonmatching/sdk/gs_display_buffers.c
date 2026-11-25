#include "sdk_display.h"

void GsDefDispBuff(unsigned short x0, unsigned short y0,
                   unsigned short x1, unsigned short y1)
{
    short gpu_offsets = PSDGPU;

    SdkDisplayX[0] = x0;
    SdkDisplayX[1] = x1;
    SdkDisplayY[0] = y0;
    SdkDisplayY[1] = y1;
    if (gpu_offsets) {
        SdkDisplayOffsetX[0] = SdkDisplayOffsetX[1] = 0;
        SdkDisplayOffsetY[0] = SdkDisplayOffsetY[1] = 0;
    } else {
        SdkDisplayOffsetX[0] = x0;
        SdkDisplayOffsetX[1] = x1;
        SdkDisplayOffsetY[0] = y0;
        SdkDisplayOffsetY[1] = y1;
    }
    GsSetDrawBuffClip();
    GsSetDrawBuffOffset();
}
