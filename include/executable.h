#ifndef TENCHU2_EXECUTABLE_H
#define TENCHU2_EXECUTABLE_H

#include "cd.h"

typedef struct EXEC {
    unsigned long pc0, gp0;
    unsigned long t_addr, t_size;
    unsigned long d_addr, d_size;
    unsigned long b_addr, b_size;
    unsigned long s_addr, s_size;
    unsigned long sp, fp, gp, ret, base;
} EXEC;

EXEC *CdReadExec(char *name);
long Exec(EXEC *executable, long argc, char **argv);
int StopCallback(void);
int ResetCallback(void);
int VSync(int mode);
void CdFlush(void);

void ShowLoadingScreen(void);
extern char SaveExecutablePath[];
extern char MenuExecutablePath[];
extern char GameExecutablePath[];
void LaunchExecutable(char *name, VSyncHandler callback);

#endif
