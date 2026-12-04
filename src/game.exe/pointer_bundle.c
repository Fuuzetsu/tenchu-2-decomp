#include "file.h"
#include "memory.h"

PointerBundle *RelocatePointerBundle(void *data)
{
    PointerBundle *bundle = data;
    short index;

    for (index = 0; index < bundle->count; index++)
        bundle->entries[index] = (char *)((unsigned int)bundle->entries[index] +
                                        (unsigned int)bundle + POINTER_BUNDLE_HEADER_BYTES);
    bundle->count |= POINTER_BUNDLE_RELOCATED;
    return bundle;
}

PointerBundle *FreePointerBundle(PointerBundle *bundle)
{
    if (bundle->count < 0)
        vfree(bundle);
    return 0;
}
