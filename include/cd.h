#ifndef TENCHU2_CD_H
#define TENCHU2_CD_H

typedef struct CdlLOC {
    unsigned char minute, second, sector, track;
} CdlLOC;

typedef struct CdlFILE {
    CdlLOC pos;
    unsigned long size;
    char name[16];
} CdlFILE;

typedef void (*VSyncHandler)(void);

#define CdlSetmode 14
#define CdlModeSpeed 0x80

int CdInit(void);
int CdControlB(unsigned char command, unsigned char *parameters, unsigned char *result);
int VSyncCallback(VSyncHandler callback);

#endif
