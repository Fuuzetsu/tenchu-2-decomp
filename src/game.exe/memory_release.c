#include "memory.h"

void *vfree(void *allocation)
{
    MemoryBlock *previous = 0;
    MemoryBlock *block;

    for (block = MEMORY_BASE; block != 0; block = block->next)
    {
        if (block + 1 == allocation)
        {
            block->words &= MEMORY_SIZE_MASK;
            if (previous != 0 && !(previous->words & MEMORY_USED))
            {
                previous->words += 2 + block->words;
                previous->next = block->next;
                block = previous;
            }
            if (block->next != 0 && !(block->next->words & MEMORY_USED))
            {
                block->words += 2 + block->next->words;
                block->next = block->next->next;
            }
            break;
        }
        previous = block;
    }
    return 0;
}

int vsize(void *allocation)
{
    int size = 0;
    MemoryBlock *block;

    if (allocation != 0)
        size = ((MemoryBlock *)allocation - 1)->words << 2;
    else
    {
        for (block = MEMORY_BASE; block != 0 && LastAllocation != 0; block = block->next)
        {
            if (!(block->words & MEMORY_USED) && size < (int)block->words)
                size = block->words;
        }
        size <<= 2;
    }
    return size;
}
