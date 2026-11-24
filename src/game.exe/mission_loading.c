#include "file.h"
#include "graphics.h"
#include "memory.h"
#include "mission.h"
#include "model_draw.h"

void ShowMissionLoading(short step)
{
    GsIMAGE image;
    RECT rectangle;
    short pixels[16];
    short y, x, end, color, intensity, green, red;
    short *source;

    if (step >= 0) {
        if (step == 0 && MissionLoadingImage == 0)
            MissionLoadingImage = LoadFile(MissionLoadingImagePath);
        GsGetTimInfo(MissionLoadingImage + 1, &image);
        rectangle.h = 1;
        for (y = 0; y < (unsigned short)(image.ph / 9); y++) {
            /* Row/glyph strides stay fixed even when the TIM width differs. */
            source = (short *)image.pixel + (short)(step % 10) * 256 + y * 16;
            for (x = 0; x < image.pw; x++) {
                if (step >= 10) {
                    color = source[x];
                    intensity = (color >> 10) & 31;
                    green = (color >> 5) & 31;
                    if (intensity < green)
                        intensity = green;
                    red = color & 31;
                    intensity = intensity >= red ? intensity / 2 : red / 2;
                    pixels[x] = (intensity << 10) + (intensity << 5) + intensity;
                } else
                    pixels[x] = source[x] & 0x7fff;
            }
            for (x = 0; x < image.pw && pixels[x] == 0; x++)
                ;
            for (end = x; end < image.pw && pixels[end] != 0; end++)
                ;
            /* Only the first opaque run is uploaded, rounded to pixel pairs. */
            if (x != image.pw) {
                if (x & 1)
                    x--;
                if (end & 1)
                    end++;
                rectangle.x = x + (((short)(step % 10) - 4) * 20 -
                                   (image.pw / 2 - 160));
                rectangle.y = y + (DrawingPage == 0 ? 448 : 208);
                rectangle.w = end - x;
                LoadImage(&rectangle, (unsigned long *)(pixels + x));
            }
        }
        DrawSync(0);
        if (step == 0) {
            for (y = 1; y < 9; y++)
                ShowMissionLoading(y + 10);
        }
    } else if (MissionLoadingImage != 0)
        MissionLoadingImage = vfree(MissionLoadingImage);
}
