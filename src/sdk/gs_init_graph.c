#include "sdk_display.h"

void GsInitGraph(unsigned short width, unsigned short height,
                 unsigned short mode, unsigned short dither,
                 unsigned short vram_mode)
{
    GsConfigureDisplay(width, height, mode, dither, vram_mode);
    gte_init();
    PSDIDX = 0;
    GsResetGraphState(width, height);
    GsSetDrawBuffClip();
    GsSetDrawBuffOffset();
}
