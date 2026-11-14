#ifndef TENCHU2_FILE_H
#define TENCHU2_FILE_H

#include "cd.h"

typedef struct FileKey {
    unsigned int directory;
    unsigned int name;
} FileKey;

typedef struct PackedFileEntry {
    char *data;
    FileKey key;
} PackedFileEntry;

typedef struct FilePack {
    int count;
    PackedFileEntry entries[1];
} FilePack;

typedef struct VolumeFile {
    int sector;
    unsigned int size;
    FileKey key;
} VolumeFile;

enum FileReadPhase {
    FILE_READ_IDLE = -1,
    FILE_READ_SEEK = 0,
    FILE_READ_WAIT_SEEK = 1,
    FILE_READ_DATA = 2
};

typedef struct PointerBundle {
    int count;
    char *entries[1];
} PointerBundle;

#define POINTER_BUNDLE_RELOCATED 0x80000000u

extern FilePack *PackedFiles;
extern unsigned int FilePackSize;
extern VolumeFile DiscFile;
extern VSyncHandler FileVSyncCallback;
extern short FileDirectory;
extern char MissingFileFormat[];
extern short FileReadState;
extern short FixedFileReadBuffer;
extern void *FileReadBuffer;
extern void *OverlayLoadBase;
extern int FileReadSectorCount;
extern int FileReadRemainingSectors;
extern int TotalReadSectors;
extern char FileReadName[];

void InitFileSystem(short directory);
void *LoadFile(char *name);
short FileExists(char *name);
void *FindPackedFile(char *name);
short LoadFilePack(char *name);
int FindDiscFile(char *name);
void *LoadModule(char *name);
void *LoadDiscFile(char *name);
short BeginFileRead(char *name);
void *PollFileRead(void);
unsigned int HashFileName(char *name);
PointerBundle *RelocatePointerBundle(void *data);
PointerBundle *FreePointerBundle(PointerBundle *bundle);

#endif
