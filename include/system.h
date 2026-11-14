#ifndef TENCHU2_SYSTEM_H
#define TENCHU2_SYSTEM_H

typedef void (*CleanupCallback)(void);

extern short CleanupCallbackCount;
extern CleanupCallback CleanupCallbacks[];
extern unsigned int BootRandomSeed;
extern char DefaultErrorTitle[];

void RegisterCleanupCallback(CleanupCallback callback);
void SystemOut(char *message);

#endif
