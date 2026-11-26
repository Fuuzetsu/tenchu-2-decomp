#include "menu_card.h"

int ReadMenuCardDirectory(int port)
{
    int result, i;

    MenuCardBlocksUsed[port] = 0;
    result = MemCardGetDirentry(port << 4, MenuCardAllFiles,
        MenuCardDirectory[port], &MenuCardDirectoryCounts[port], 0, 15);
    if (result == 0) {
        for (i = 0; i < MenuCardDirectoryCounts[port]; i++)
            MenuCardBlocksUsed[port] +=
                (MenuCardDirectory[port][i].size + 8191) >> 13;
    }
    return result;
}
