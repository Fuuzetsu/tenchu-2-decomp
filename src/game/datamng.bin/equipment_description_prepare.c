#include "mission_scenario.h"
#include "gpu_packets.h"

void *memset(void *destination, int value, unsigned int size);
long Krom2RawAdd(unsigned long code);

enum {
    DESCRIPTION_CELL_SIZE = 16,
    DESCRIPTION_MAX_TEXT_BYTES = 32,
    DESCRIPTION_VRAM_Y = 480,
    DESCRIPTION_TEXTURE_V = 224,
    DESCRIPTION_WHITE = 0x7fff,
    DESCRIPTION_OUTLINE = 0x1ce7
};

/* Adapted from T1 SetupTelop; T2 uses its own VRAM strip and no custom star. */
void PrepareEquipmentDescription(const unsigned char *text, short line)
{
    short bitmap[DESCRIPTION_CELL_SIZE][DESCRIPTION_CELL_SIZE];
    RECT rect;
    short n, x, y, *font, bits;
    unsigned short raw_bits;
    int line_y, row, texture_v;

    EquipmentDescriptionQuad.u1 = 0;
    EquipmentDescriptionQuad.u0 = 0;
    if ((text[0] & 0x80) && (text[2] & 0x80)) {
        rect.x = 0;
        rect.y = DESCRIPTION_VRAM_Y - line * DESCRIPTION_CELL_SIZE;
        rect.w = 256;
        rect.h = EQUIPMENT_DESCRIPTION_GLYPH_ROWS;
        line_y = line * DESCRIPTION_CELL_SIZE;
        ClearImage(&rect, 0, 0, 0);
        DrawSync(0);
        rect.w = DESCRIPTION_CELL_SIZE;
        rect.h = EQUIPMENT_DESCRIPTION_GLYPH_ROWS;
        if (!*text) {
            EquipmentDescriptionQuad.u1 = 0;
            EquipmentDescriptionQuad.u0 = 0;
            return;
        }

        n = 0;
        while (1) {
            if (n >= DESCRIPTION_MAX_TEXT_BYTES)
                break;
            font = (short *)Krom2RawAdd((text[n] << 8) | text[n + 1]);
            if (font != (short *)-1) {
                for (y = 0; y < EQUIPMENT_DESCRIPTION_GLYPH_ROWS; y++) {
                    raw_bits = font[y];
                    bits = raw_bits >> 8;
                    bits |= raw_bits << 8;
                    for (x = 0; x < DESCRIPTION_CELL_SIZE; x++)
                        bitmap[y][DESCRIPTION_CELL_SIZE - 1 - x] =
                            (bits >> x) & 1 ? DESCRIPTION_WHITE : 0;
                }
                x = 1;
                y = 1;
                do {
                    if (!bitmap[y][x] &&
                        ((bitmap[y - 1][x] == DESCRIPTION_WHITE &&
                          bitmap[y][x - 1] == DESCRIPTION_WHITE) ||
                         (bitmap[y][x - 1] == DESCRIPTION_WHITE &&
                          bitmap[y + 1][x] == DESCRIPTION_WHITE) ||
                         (bitmap[y + 1][x] == DESCRIPTION_WHITE &&
                          bitmap[y][x + 1] == DESCRIPTION_WHITE) ||
                         (bitmap[y][x + 1] == DESCRIPTION_WHITE &&
                          bitmap[y - 1][x] == DESCRIPTION_WHITE)))
                        bitmap[y][x] = DESCRIPTION_OUTLINE;
                    x++;
                    row = y;
                    if (x >= DESCRIPTION_CELL_SIZE - 1) {
                        x = 1;
                        y = row + 1;
                    } else {
                        y = row;
                    }
                } while (y < EQUIPMENT_DESCRIPTION_GLYPH_ROWS - 1);
                LoadImage(&rect, (unsigned long *)bitmap);
                DrawSync(0);
                rect.x += rect.w;
            }
            n += 2;
            if (!text[n])
                break;
        }

        memset(&EquipmentDescriptionQuad, 0xff, sizeof(EquipmentDescriptionQuad));
        texture_v = DESCRIPTION_TEXTURE_V - line_y;
        x = (unsigned short)rect.x - 1;
        setPolyFT4(&EquipmentDescriptionQuad);
        EquipmentDescriptionQuad.u2 = 0;
        EquipmentDescriptionQuad.u0 = 0;
        EquipmentDescriptionQuad.v1 = texture_v;
        EquipmentDescriptionQuad.v0 = texture_v;
        EquipmentDescriptionQuad.u3 = x;
        EquipmentDescriptionQuad.u1 = x;
        EquipmentDescriptionQuad.v3 = (unsigned char)rect.h + texture_v;
        EquipmentDescriptionQuad.v2 = (unsigned char)rect.h + texture_v;
        EquipmentDescriptionQuad.tpage = GetTPage(2, 0, 0,
            DESCRIPTION_VRAM_Y - (short)line_y);
    }
}
