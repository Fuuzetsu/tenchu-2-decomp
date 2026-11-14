#include "graphics.h"
#include "file.h"

short LoadTimBundle(void *data)
{
    PointerBundle *bundle;
    int index;

    DeferImageSync = 1;
    index = 0;
    bundle = RelocatePointerBundle(data);
    for (; index < (int)(bundle->count & 0x7fffffff); index++)
        LoadTimImage((unsigned long *)bundle->entries[index]);
    DeferImageSync = 0;
    FreePointerBundle(bundle);
    DrawSync(0);
    return index;
}
