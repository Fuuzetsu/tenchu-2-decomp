#include "file.h"
#include "memory.h"

char *strcpy(char *destination, const char *source);

void *LoadModule(char *name)
{
    FixedFileReadBuffer = 1;
    FileReadBuffer = OverlayLoadBase;
    return LoadFile(name);
}

void *LoadDiscFile(char *name)
{
    short status;
    void *data;

    do
    {
        status = BeginFileRead(name);
    } while (status < 0);
    if (status == 0)
        return 0;
    do
    {
        data = PollFileRead();
    } while (data == 0);
    return data;
}

short BeginFileRead(char *name)
{
    int size;

    strcpy(FileReadName, name);
    if (FileReadState != FILE_READ_IDLE)
        return -1;
    size = FindDiscFile(name);
    if (size < 0)
        return -1;
    if (size == 0)
        return 0;
    FileReadSectorCount = size / FILE_SECTOR_BYTES + 1;
    TotalReadSectors += FileReadSectorCount;
    if (!FixedFileReadBuffer)
        FileReadBuffer = valloc(FileReadSectorCount * FILE_SECTOR_BYTES);
    FileReadState = FILE_READ_SEEK;
    PollFileRead();
    return FileReadRemainingSectors = FileReadSectorCount;
}
