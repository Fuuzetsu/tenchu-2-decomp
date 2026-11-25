#include "sdk_sprite.h"

/* Complete draft: 1,284 bytes against 1,272; the 176-byte frame is unchanged. */
void GsSortSprite(GsSPRITE *sprite, GsOT *ot, unsigned short priority)
{
    MATRIX matrix;
    SVECTOR rotation;
    VECTOR translation;
    SVECTOR top_left, top_right, bottom_left, bottom_right;
    long xy0, xy1, xy2, xy3, perspective, flags;
    unsigned long attribute, color, clut, page;
    unsigned long *packet;
    int simple, x, y, u0, v0, u1, v1;

    attribute = sprite->attribute;
    if ((long)attribute < 0 || sprite->w == 0 || sprite->h == 0)
        return;
    simple = 0;
    packet = (unsigned long *)SdkWorkBase;
    if (*(long *)&sprite->scalex == 0x10001000 && sprite->rotate == 0)
        simple = (attribute & 0xc00000) == 0;
    /* Bit 27 forces the rectangle path even with rotation, scale or flips. */
    if (((attribute >> 27) & 1) | simple) {
        x = sprite->x;
        y = sprite->y;
        packet[1] = (sprite->tpage & 0x1f) | ((attribute >> 17) & 0x180) |
                    0xe1000200 | ((attribute >> 23) & 0x60);
        color = ((attribute >> 5) & 0x2000000) |
                ((attribute << 18) & 0x1000000) | 0x64000000 |
                (sprite->b << 16) | (sprite->g << 8) | sprite->r;
        x += GsORGOFSX;
        y += GsORGOFSY;
        packet[2] = color;
        packet[3] = ((x - sprite->mx) & 0xffff) |
                    ((y - sprite->my) << 16);
        packet[4] = sprite->u | (sprite->v << 8) | (sprite->cy << 22) |
                    ((sprite->cx << 12) & 0x3f0000);
        packet[5] = sprite->w | (sprite->h << 16);
        packet = GsLinkPacket(packet, ot, priority, 5);
    } else {
        if (sprite->rotate == 0)
            matrix = GsIDMATRIX;
        else {
            rotation.vx = rotation.vy = 0;
            rotation.vz = sprite->rotate / 360;
            RotMatrix(&rotation, &matrix);
        }
        if (*(long *)&sprite->scalex != 0x10001000) {
            translation.vx = sprite->scalex;
            translation.vy = sprite->scaley;
            translation.vz = 0;
            ScaleMatrix(&matrix, &translation);
        }
        translation.vx = sprite->x;
        translation.vy = sprite->y;
        translation.vz = GetGeomScreen();
        TransMatrix(&matrix, &translation);
        SetRotMatrix(&matrix);
        SetTransMatrix(&matrix);
        x = -sprite->mx;
        y = -sprite->my;
        setVector(&top_left, x, y, 0);
        setVector(&top_right, sprite->w + x, y, 0);
        setVector(&bottom_left, x, sprite->h + y, 0);
        setVector(&bottom_right, sprite->w + x, sprite->h + y, 0);
        RotTransPers4(&top_left, &top_right, &bottom_left, &bottom_right,
                     &xy0, &xy1, &xy2, &xy3, &perspective, &flags);
        /* Texture endpoints use only the low dimension byte, unlike corners. */
        if (attribute & 0x800000) {
            u0 = sprite->u + (unsigned char)sprite->w - 1;
            u1 = sprite->u;
        } else {
            u0 = sprite->u;
            u1 = sprite->u + (unsigned char)sprite->w - 1;
        }
        if (attribute & 0x400000) {
            v0 = sprite->v + (unsigned char)sprite->h - 1;
            v1 = sprite->v;
        } else {
            v0 = sprite->v;
            v1 = sprite->v + (unsigned char)sprite->h - 1;
        }
        color = ((attribute >> 5) & 0x2000000) |
                ((attribute << 18) & 0x1000000) | 0x2c000000 |
                (sprite->b << 16) | (sprite->g << 8) | sprite->r;
        packet[2] = xy0;
        packet[1] = color;
        clut = (sprite->cy << 22) | ((sprite->cx << 12) & 0x3f0000);
        packet[4] = xy1;
        packet[3] = (u0 & 255) | ((v0 & 255) << 8) | clut;
        page = sprite->tpage;
        packet[6] = xy2;
        packet[7] = (u0 & 255) | ((v1 & 255) << 8);
        packet[8] = xy3;
        packet[9] = (u1 & 255) | ((v1 & 255) << 8);
        packet[5] = (u1 & 255) | ((v0 & 255) << 8) |
                    ((page & 0x1f) << 16) | ((attribute >> 1) & 0x1800000) |
                    ((attribute >> 7) & 0x600000);
        packet = GsLinkPacket(packet, ot, priority, 9);
    }
    SdkWorkBase = (unsigned char *)packet;
}
