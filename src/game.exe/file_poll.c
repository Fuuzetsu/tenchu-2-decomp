#include "file.h"
#include "memory.h"

void *PollFileRead(void)
{
    unsigned char location[16];
    int mode = CdlModeSpeed;
    int status;

    switch (FileReadState)
    {
    case FILE_READ_IDLE:
        return 0;

    case FILE_READ_SEEK:
        if (CdDiskReady(1) != CdlComplete)
            return 0;
        while (!CdControlB(CdlSetmode, (unsigned char *)&mode, 0))
        {
        }
        FileReadState = FILE_READ_WAIT_SEEK;
        CdIntToPos(DiscFile.sector, (CdlLOC *)location);
        CdControl(CdlSeekL, location, 0);
        return 0;

    case FILE_READ_WAIT_SEEK:
        status = CdSync(1, 0);
        if (status != CdlComplete)
        {
            if (status == CdlDiskError)
                break;
            return 0;
        }
        if (CdRead(FileReadSectorCount, FileReadBuffer, CdlModeSpeed))
        {
            FileReadState = FILE_READ_DATA;
            return 0;
        }
        break;

    case FILE_READ_DATA:
        FileReadRemainingSectors = CdReadSync(1, 0);
        if (FileReadRemainingSectors == -1)
            break;
        if (FileReadRemainingSectors != 0)
            return 0;
        FileReadState = FILE_READ_IDLE;
        CdControl(CdlPause, 0, 0);
        if (!FixedFileReadBuffer)
            FileReadBuffer = vmemoryGC(vrealloc(FileReadBuffer, DiscFile.size));
        FixedFileReadBuffer = 0;
        return FileReadBuffer;

    default:
        return 0;
    }
    FileReadState = FILE_READ_SEEK;
    return 0;
}
