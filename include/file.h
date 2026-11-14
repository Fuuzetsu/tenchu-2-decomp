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

extern FilePack *PackedFiles;
extern unsigned int FilePackSize;
extern CdlFILE DiscFile;
extern VSyncHandler FileVSyncCallback;
extern short FileDirectory;
extern char MissingFileFormat[];
extern short FileReadState;
extern short FixedFileReadBuffer;
extern void *FileReadBuffer;
extern void *OverlayLoadBase;
extern int FileReadSectorCount;
extern int FileReadInitialSectors;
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

#endif
