#include "file.h"
#include "system.h"

int sprintf(char *destination, const char *format, ...);

void InitFileSystem(short directory)
{
    short mode = CdlModeSpeed;

    FileVSyncCallback = 0;
    FileDirectory = directory;
    CdInit();
    CdControlB(CdlSetmode, (unsigned char *)&mode, 0);
}

void *LoadFile(char *name)
{
    char message[160];
    void *data = FindPackedFile(name);

    if (data != 0)
        return data;
    VSyncCallback(FileVSyncCallback);
    data = LoadDiscFile(name);
    VSyncCallback(0);
    if (data == 0)
    {
        sprintf(message, MissingFileFormat, name);
        SystemOut(message);
    }
    return data;
}

short FileExists(char *name)
{
    int size;

    if (FindPackedFile(name) != 0)
        return 1;
    do
    {
        size = FindDiscFile(name);
    } while (size < 0);
    return size != 0;
}
