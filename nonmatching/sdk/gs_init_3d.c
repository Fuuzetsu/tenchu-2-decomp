#include "sdk_graphics.h"

void GsInit3D(void)
{
    SdkScreenPosition[0] = HWD0 / 2;
    SdkScreenPosition[1] = VWD0 / 2;
    GsSetDrawBuffOffset();
    GsCLIP3near = 10;
    GsLIGHT_MODE = 0;
    SdkDepthLimit = 0x3fff;
}
