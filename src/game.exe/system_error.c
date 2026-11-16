#include "system.h"
#include "debug_menu.h"

void exit(int status) __attribute__((noreturn));

void SystemOut(char *message)
{
    if (message == 0)
        message = DefaultErrorTitle;
    DebugMenu(message, 0);
    exit(0);
}
