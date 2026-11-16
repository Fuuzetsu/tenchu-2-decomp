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

typedef struct CdlFILTER {
    unsigned char file, chan;
    unsigned short pad;
} CdlFILTER;

typedef void (*VSyncHandler)(void);

#define CdlSetmode 14
#define CdlSetloc 2
#define CdlSetfilter 13
#define CdlGetlocP 17
#define CdlSeekL 0x15
#define CdlSeekP 0x16
#define CdlReadS 0x1b
#define CdlPause 9
#define CdlModeSpeed 0x80
#define CdlModeRT 0x40
#define CdlModeSF 8
#define CdlComplete 2
#define CdlDiskError 5

int CdInit(void);
int CdDiskReady(int mode);
int CdSync(int mode, unsigned char *result);
int CdRead(int sectors, unsigned long *buffer, int mode);
int CdReadSync(int mode, unsigned char *result);
CdlLOC *CdIntToPos(int sector, CdlLOC *position);
int CdPosToInt(CdlLOC *position);
CdlFILE *CdSearchFile(CdlFILE *file, char *name);
int CdControl(unsigned char command, unsigned char *parameters, unsigned char *result);
int CdControlB(unsigned char command, unsigned char *parameters, unsigned char *result);
int CdControlF(unsigned char command, unsigned char *parameters);
int CdLastCom(void);
int VSyncCallback(VSyncHandler callback);

#endif
