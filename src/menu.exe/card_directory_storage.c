#include "menu_card.h"

/* Two 600-byte port strides; each directory request permits fifteen 40-byte entries. */
MenuCardDirectoryEntry MenuCardDirectory[MENU_CARD_PORT_COUNT][MENU_CARD_DIRECTORY_ENTRIES];
