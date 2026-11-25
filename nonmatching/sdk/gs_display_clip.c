#include "sdk_display.h"

void GsSetDrawBuffClip(void)
{
    GsDRAWENV.clip.h = CLIP2.h;
    GsDRAWENV.clip.w = CLIP2.w;
    GsDRAWENV.clip.x = CLIP2.x + SdkDisplayX[PSDIDX];
    GsDRAWENV.clip.y = CLIP2.y + SdkDisplayY[PSDIDX];
    PutDrawEnv(&GsDRAWENV);
}
