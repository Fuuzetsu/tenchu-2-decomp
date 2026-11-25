#include "trial_mission.h"
#include "model_draw.h"

/* Expand four-bit pixels directly into the other framebuffer. A zero palette
 * value is transparent; bit 15 alone still produces an uploaded pixel. */
void DrawTrialPauseImage(void *data, int center_x, int center_y)
{
    RECT rect;
    GsIMAGE image;
    short pixel;
    short *pixels, *palette;
    int x, y;

    GsGetTimInfo((unsigned long *)data + 1, &image);
    pixels = (short *)image.pixel;
    palette = (short *)image.clut;
    x = y = 0;
    while (y < image.ph) {
        pixel = palette[(pixels[y * image.pw + (x >> 2)] >> ((x & 3) * 4)) & 15];
        if (pixel) {
            rect.x = center_x - image.pw * 2 + x;
            rect.y = center_y - (image.ph >> 1) + y + (1 - DrawingPage) * 240;
            rect.w = 1;
            rect.h = 1;
            LoadImage(&rect, (unsigned long *)&pixel);
        }
        if (++x >= image.pw * 4) {
            x = 0;
            y++;
        }
    }
    DrawSync(0);
}
