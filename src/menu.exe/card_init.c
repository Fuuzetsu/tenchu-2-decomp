#include "menu_card.h"
#include "system.h"

void InitMenuMemoryCard(void)
{
    MemCardInit(1);
    MemCardStart();
    RegisterCleanupCallback(StopMenuMemoryCard);
    MenuCardFlags[0] = MENU_CARD_CHECK_AGAIN;
    MenuCardFlags[1] = MENU_CARD_CHECK_AGAIN;
    MenuCardSkipNextScan = 0;
}

void StopMenuMemoryCard(void)
{
    MemCardStop();
    MemCardEnd();
}
