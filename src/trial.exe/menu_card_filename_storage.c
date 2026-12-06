#include "trial_menu.h"

/* Two port strides of 360 bytes; compaction reads through filename slot 14. */
char TrialMenuCardFileNames[MENU_CARD_PORT_COUNT]
                          [MENU_CARD_DIRECTORY_ENTRIES]
                          [TRIAL_CARD_FILENAME_BYTES];
