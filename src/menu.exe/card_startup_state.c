#include "menu_card.h"

int StartupCardState = STARTUP_CARD_INIT;
int StartupCardTicks = 0;
int StartupCardMissingRetries = 0;
int StartupCardChecked = 1;
char *StartupCardBuffer = 0;
