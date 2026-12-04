#include "graphics.h"
#include "file.h"

short LoadTimBundle(void *data)
{
    PointerBundle *bundle;
    int index;

    DeferImageSync = 1;
    index = 0;
    bundle = RelocatePointerBundle(data);
    for (; index < (int)(bundle->count & POINTER_BUNDLE_COUNT_MASK); index++)
        LoadTimImage((unsigned long *)bundle->entries[index]);
    DeferImageSync = 0;
    /* The original frees the bundle before the final GPU synchronization. */
    FreePointerBundle(bundle);
    DrawSync(0);
    return index;
}
