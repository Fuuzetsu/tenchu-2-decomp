#include "graphics.h"

typedef struct TimBlockPosition {
    short x, y;
} TimBlockPosition;

typedef struct TimBlockSize {
    unsigned short width, height;
} TimBlockSize;

enum {
    TIM_CLUT_FLAG_SHIFT = 3,
    TIM_BYTE_TO_WORD_SHIFT = 2
};

/* The input starts at the mode word, after the file ID. Block lengths are
 * unchecked byte counts; conversion to words discards their low two bits. */
void GsGetTimInfo(unsigned long *image, GsIMAGE *tim)
{
    unsigned long *pixel;

    tim->pmode = *image;
    if ((tim->pmode >> TIM_CLUT_FLAG_SHIFT) & 1) {
        image++;
        pixel = image + (*image >> TIM_BYTE_TO_WORD_SHIFT);
        image++;
        tim->cx = ((TimBlockPosition *)image)->x;
        tim->cy = ((TimBlockPosition *)image)->y;
        image++;
        tim->cw = ((TimBlockSize *)image)->width;
        tim->ch = ((TimBlockSize *)image)->height;
        image++;
        tim->clut = image;

        pixel++;
        tim->px = ((TimBlockPosition *)pixel)->x;
        tim->py = ((TimBlockPosition *)pixel)->y;
        pixel++;
        tim->pw = ((TimBlockSize *)pixel)->width;
        tim->ph = ((TimBlockSize *)pixel)->height;
        pixel++;
        tim->pixel = pixel;
    } else {
        image += 2;
        tim->px = ((TimBlockPosition *)image)->x;
        tim->py = ((TimBlockPosition *)image)->y;
        image++;
        tim->pw = ((TimBlockSize *)image)->width;
        tim->ph = ((TimBlockSize *)image)->height;
        image++;
        tim->pixel = image;
    }
}
