#include "menu_card.h"

int sprintf(char *destination, const char *format, ...);

/* These palette and image bytes remain in the original asset spans. */
extern unsigned char TrialProgressIconPalette[32], TrialProgressIconFrames[3][128];

void InitTrialProgressSaveHeader(MenuCardFileHeader *header, const char *title)
{
    header->magic[0] = 'S';
    header->magic[1] = 'C';
    header->icon_type = MENU_SAVE_ICON_ONE_FRAME;
    header->blocks = 1;
    sprintf(header->title, title);
    /* All three frames are copied even though the header selects one frame.
     * Unlike the standalone menu helper, this leaves reserved bytes intact. */
    __builtin_memcpy(header->palette, TrialProgressIconPalette, sizeof(header->palette));
    __builtin_memcpy(header->icons[0], TrialProgressIconFrames[0], sizeof(header->icons[0]));
    __builtin_memcpy(header->icons[1], TrialProgressIconFrames[1], sizeof(header->icons[1]));
    __builtin_memcpy(header->icons[2], TrialProgressIconFrames[2], sizeof(header->icons[2]));
}
