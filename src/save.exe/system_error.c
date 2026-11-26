#include "system.h"

void exit(int status) __attribute__((noreturn));

/* This executable discards the diagnostic string and exits immediately. */
void SystemOut(char *message)
{
    exit(0);
}
