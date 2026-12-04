#include "memory.h"
#include "graphics.h"
#include "system.h"
#include "debug_menu.h"
#include "file.h"

/* Original diagnostic strings and resource paths; spelling and case are retained. */
char OutOfMemoryMessage[] = "no-memory";
char LoadingImagePath[] = "o:\\cdimage\\game\\image\\kuji.tim";
char DefaultErrorTitle[] = "system-out";
char DebugMenuTitleFormat[] = "~c888%s\n\n";
char DebugMenuSelectedPrefix[] = "~c888>~c800";
char DebugMenuMoreText[] = "   ~c888...\n";
char MissingFileFormat[] = "no-file\n[%s]";
char VolumeDiscPath[] = "\\TENCHU2\\VOLUME.DAT;1";
