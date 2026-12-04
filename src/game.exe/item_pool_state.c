#include "item.h"

ItemSlot *ItemStorage = 0;
ItemSlot **ItemFreeCursor = 0;
int ItemAimTicks = 0;
short ItemResetPending = 0;
