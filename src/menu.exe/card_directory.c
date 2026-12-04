#include "menu_card.h"

int ReadMenuCardDirectory(int port)
{
    int result, i;

    MenuCardBlocksUsed[port] = 0;
    result = MemCardGetDirentry(port << 4, MenuCardAllFiles,
        MenuCardDirectory[port], &MenuCardDirectoryCounts[port], 0, MENU_CARD_DIRECTORY_ENTRIES);
    if (result == MENU_CARD_RESULT_OK) {
        for (i = 0; i < MenuCardDirectoryCounts[port]; i++)
            MenuCardBlocksUsed[port] +=
                (MenuCardDirectory[port][i].size + (MENU_SAVE_BLOCK_BYTES - 1)) >> MENU_CARD_BLOCK_SHIFT;
    }
    return result;
}
