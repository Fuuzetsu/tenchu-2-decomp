#include "trial_menu_overlay.h"

void DrawTrialRecordCode(char *text, short x, short y, int color)
{
    GsSPRITE sprite = *GetTrialMenuSprite(55);
    int i, glyph;
    unsigned char base_u, base_v, character;

    sprite.x = x;
    sprite.y = y;
    sprite.r = color;
    sprite.g = color >> 8;
    sprite.b = color >> 16;
    sprite.w >>= 4;
    sprite.mx = sprite.w >> 1;
    sprite.h >>= 2;
    sprite.my = sprite.h >> 1;
    base_u = sprite.u;
    base_v = sprite.v;
    for (i = 0; (character = text[i]) != 0; i++) {
        glyph = character;
        if (glyph == '+')
            glyph = 62;
        else if (glyph == '-')
            glyph = 63;
        else if ((unsigned int)character < 'A')
            glyph -= '0';
        else if ((unsigned int)character < 'b') /* Retail includes 'a' in this branch. */
            glyph -= 'A' - 10;
        else
            glyph -= 'a' - 36;
        sprite.u = base_u + (glyph & 15) * 8;
        sprite.v = base_v + (glyph >> 4) * 8;
        DrawSprite(&sprite, 1);
        sprite.x += 8;
        if (i == 12) {
            sprite.x = x;
            sprite.y += 8;
        }
    }
}
