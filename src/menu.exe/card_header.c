#include "menu_card.h"

int sprintf(char *destination, const char *format, ...);
void *memset(void *memory, int value, unsigned int size);

void InitMenuCardFileHeader(MenuCardFileHeader *header, const char *title)
{
    header->magic[0] = 'S';
    header->magic[1] = 'C';
    header->icon_type = MENU_SAVE_ICON_THREE_FRAMES;
    header->blocks = 1;
    /* A null title leaves the stored title untouched; otherwise it is a format. */
    if (title)
        sprintf(header->title, title);
    memset(header->reserved, 0, sizeof(header->reserved));
    __builtin_memcpy(header->palette, MenuCardIconPalette, sizeof(header->palette));
    __builtin_memcpy(header->icons[0], MenuCardIconFrames[0], sizeof(header->icons[0]));
    __builtin_memcpy(header->icons[1], MenuCardIconFrames[1], sizeof(header->icons[1]));
    __builtin_memcpy(header->icons[2], MenuCardIconFrames[2], sizeof(header->icons[2]));
}
