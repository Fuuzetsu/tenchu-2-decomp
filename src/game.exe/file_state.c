#include "file.h"

FilePack *PackedFiles = 0;
unsigned int FilePackSize = 0;
short FileReadState = FILE_READ_IDLE;
void *FileReadBuffer = 0;
short FixedFileReadBuffer = 0;
VSyncHandler FileVSyncCallback = 0;
int TotalReadSectors = 0;
int FileReadSectorCount = 0;
int FileReadRemainingSectors = 0;
int VolumeFileCount = 0;
int VolumeDirectoryCount = 0;
