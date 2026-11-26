#include "menu_card.h"

int SyncMenuMemoryCard(int mode)
{
    return MemCardSync(mode, &MenuCardCommand, &MenuCardResult);
}
