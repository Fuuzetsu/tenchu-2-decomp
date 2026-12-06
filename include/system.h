#ifndef TENCHU2_SYSTEM_H
#define TENCHU2_SYSTEM_H

typedef void (*CleanupCallback)(void);

/* Inferred from the repeated 64-byte intervals; registration is unchecked. */
enum { CLEANUP_CALLBACK_CAPACITY = 16 };

extern short CleanupCallbackCount;
extern CleanupCallback CleanupCallbacks[CLEANUP_CALLBACK_CAPACITY];
extern unsigned int BootRandomSeed;
extern char DefaultErrorTitle[];

void RegisterCleanupCallback(CleanupCallback callback);
void SystemOut(char *message);

#endif
