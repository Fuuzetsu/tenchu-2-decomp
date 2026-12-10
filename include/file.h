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

/* Pack offsets start after the count word. Loading leaves a 16 KiB heap reserve;
 * its unsigned subtraction is intentionally not clamped for smaller heaps. */
enum { FILE_PACK_HEADER_BYTES = 4, FILE_PACK_HEAP_RESERVE_BYTES = 0x4000 };

/* LoadFilePack(NULL) frees the published pack; this sentinel only detaches it. */
#define FILE_PACK_DETACH ((char *)-1)

typedef struct VolumeFile {
    int sector;
    unsigned int size;
    FileKey key;
} VolumeFile;

enum {
    FILE_SECTOR_BYTES = 2048,
    FILE_READ_NAME_BYTES = 80,
    /* Complete 2 KiB interval before VolumeCache in all five executables.
     * The archive's directory_count remains unchecked. */
    VOLUME_DIRECTORY_CAPACITY = 256,
    VOLUME_CACHE_PAGES = 8,
    VOLUME_PAGE_INDEX_BITS = 7,
    VOLUME_PAGE_ENTRIES = 1 << VOLUME_PAGE_INDEX_BITS,
    VOLUME_PAGE_INDEX_MASK = VOLUME_PAGE_ENTRIES - 1
};

typedef struct VolumeDirectory {
    unsigned int hash;
    int first_file;
} VolumeDirectory;

typedef struct VolumeHeader {
    unsigned int magic;
    /* On-disc word skipped by the directory/file lookup. */
    unsigned int unknown04;
    int file_count;
    int directory_count;
    VolumeDirectory directories[1];
} VolumeHeader;

extern int VolumeFileCount;
extern int VolumeDirectoryCount;
extern VolumeDirectory VolumeDirectories[VOLUME_DIRECTORY_CAPACITY];
extern unsigned char VolumeCache[VOLUME_CACHE_PAGES][FILE_SECTOR_BYTES];
extern int VolumeCacheSectors[VOLUME_CACHE_PAGES];
extern short VolumeCacheLRU[VOLUME_CACHE_PAGES];
extern short VolumeCacheSlot;
extern VolumeFile *VolumePage;
extern int VolumeSector;
extern CdlLOC VolumeSeekPosition;
extern CdlFILE VolumeDiscFile;
extern char VolumeDiscPath[];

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

/* Stored offsets are relative to the first entry, after the count word. */
enum { POINTER_BUNDLE_HEADER_BYTES = 4, POINTER_BUNDLE_COUNT_MASK = 0x7fffffff };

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
/* Fixed destination supplied by each executable's linker layout. */
extern char OverlayLoadAddress[];
extern int FileReadSectorCount;
extern int FileReadRemainingSectors;
extern int TotalReadSectors;
extern char FileReadName[FILE_READ_NAME_BYTES];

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
