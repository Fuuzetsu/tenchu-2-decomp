#include "system.h"

void srand(unsigned int seed);

void RegisterCleanupCallback(CleanupCallback callback)
{
    short index;

    for (index = 0; index < CleanupCallbackCount; index++)
    {
        if (CleanupCallbacks[index] == callback)
            return;
    }
    {
        short count = CleanupCallbackCount;
        CleanupCallbacks[count++] = callback;
        CleanupCallbackCount = count;
    }
    srand(BootRandomSeed);
}
