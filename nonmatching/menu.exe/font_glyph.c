#include "menu_font.h"
#include "gpu_packets.h"

long Krom2RawAdd2(unsigned short code);

/* Complete shared renderer; S4/S5 allocation still differs in eight words. */
int DrawMenuGlyph(unsigned short code, short x, short y, int narrow)
{
    unsigned long *pixels;
    POLY_FT4 *quad;
    RECT region;
    unsigned short font_x, font_y;
    unsigned char width;

    if (narrow) {
        unsigned char *bits;
        width = 8;
        if (code < 33)
            return 0;
        bits = MenuAsciiGlyphs;
        bits += (code - 33) * 15;
        pixels = ExpandMenuGlyph(bits, narrow);
    } else {
        unsigned char *bits;
        /* DrawMenuText packs the first Shift-JIS byte in the low byte. */
        code = ((code & 255) << 8) | (code >> 8);
        width = 16;
        if (code < 0x989f)
            bits = (unsigned char *)Krom2RawAdd2(code);
        else
            bits = FindMenuExtendedGlyph(code);
        pixels = ExpandMenuGlyph(bits, 0);
    }
    quad = (POLY_FT4 *)GsGetWorkBase();
    setPolyFT4(quad);
    quad->r0 = MenuFontSprite->r;
    quad->g0 = MenuFontSprite->g;
    quad->b0 = MenuFontSprite->b;
    setXYWH(quad, x, y, width, 16);
    AllocateMenuGlyph(&font_x, &font_y, narrow);
    quad->clut = getClut(960, 255);
    /* One VRAM word stores four 4-bit texels. */
    quad->tpage = getTPage(0, 0, font_x, (short)font_y);
    setUV4(quad, ((unsigned char)font_x & 63) * 4, font_y,
           width + ((unsigned char)font_x & 63) * 4, font_y,
           ((unsigned char)font_x & 63) * 4, font_y + 16,
           width + ((unsigned char)font_x & 63) * 4, font_y + 16);
    region.w = width >> 2;
    region.h = 16;
    region.x = font_x;
    region.y = font_y;
    DrawSync(0);
    LoadImage(&region, pixels);
    addPrim(CurrentOrderingTable->org + 1, quad);
    GsSetWorkBase((unsigned char *)(quad + 1));
    return 0;
}
