#include "memory.h"

void *memcpy(void *destination, const void *source, unsigned int size);

void *valloc(unsigned int bytes)
{
    MemoryBlock spare;
    MemoryBlock *block;

    if (LastAllocation == 0)
    {
        spare.next = 0;
        spare.words = MEMORY_CAPACITY;
        memcpy(MEMORY_BASE, &spare, sizeof(spare));
    }
    bytes = (bytes >> 2) + ((bytes & 3) != 0);
    for (block = MEMORY_BASE; block != 0; block = block->next)
    {
        if (!(block->words & MEMORY_USED) && (int)bytes <= (int)block->words)
        {
            if (block->words - bytes < MEMORY_SPLIT_SLACK)
                block->words |= MEMORY_USED;
            else
            {
                spare.words = block->words - 2;
                spare.words -= bytes;
                spare.next = block->next;
                block->words = bytes | MEMORY_USED;
                block->next = (MemoryBlock *)((char *)block + ((bytes + 2) << 2));
                *block->next = spare;
            }
            break;
        }
    }
    if (block == 0)
        SystemOut(OutOfMemoryMessage);
    return LastAllocation = block + 1;
}

void *vrealloc(void *allocation, unsigned int bytes)
{
    MemoryBlock spare;
    MemoryBlock *block;
    int old_words;
    unsigned int combined;
    unsigned int next_capacity;
    void *replacement;

    if (allocation == 0)
        return valloc(bytes);
    bytes = (bytes >> 2) + ((bytes & 3) != 0);
    if (bytes == 0)
        return vfree(allocation);
    block = (MemoryBlock *)allocation - 1;
    old_words = block->words & MEMORY_SIZE_MASK;
    if (old_words >= (int)bytes)
    {
        if (old_words - bytes < MEMORY_SPLIT_SLACK)
            return LastAllocation = allocation;
        spare.words = old_words - 2;
        spare.words -= bytes;
        spare.next = block->next;
        if (block->next != 0 && !(block->next->words & MEMORY_USED))
        {
            spare.words += 2 + block->next->words;
            spare.next = block->next->next;
        }
        block->words = bytes | MEMORY_USED;
        block->next = (MemoryBlock *)((char *)block + ((bytes + 2) << 2));
        *block->next = spare;
    }
    else
    {
        if (block->next != 0 && !(block->next->words & MEMORY_USED))
        {
            next_capacity = block->next->words + 2;
            combined = old_words + next_capacity;
            if (combined >= bytes)
            {
                if (combined - bytes < MEMORY_SPLIT_SLACK)
                {
                    block->words = combined | MEMORY_USED;
                    block->next = block->next->next;
                }
                else
                {
                    spare.words = old_words + block->next->words - bytes;
                    spare.next = block->next->next;
                    block->words = bytes | MEMORY_USED;
                    block->next = (MemoryBlock *)((char *)block + ((bytes + 2) << 2));
                    *block->next = spare;
                }
                return LastAllocation = block + 1;
            }
        }
        replacement = valloc(bytes << 2);
        memcpy(replacement, allocation, old_words << 2);
        vfree(allocation);
        return LastAllocation = replacement;
    }
    return LastAllocation = block + 1;
}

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

void *vmemoryGC(void *allocation)
{
    MemoryBlock spare;
    MemoryBlock *header = (MemoryBlock *)allocation - 1;
    MemoryBlock *block;
    unsigned int words = header->words & MEMORY_SIZE_MASK;

    for (block = MEMORY_BASE; block != 0; block = block->next)
    {
        if (block == header)
            return allocation;
        if (!(block->words & MEMORY_USED))
        {
            if ((int)block->words >= (int)words)
            {
                if (block->words - words < MEMORY_SPLIT_SLACK)
                    block->words |= MEMORY_USED;
                else
                {
                    spare.words = block->words - 2;
                    spare.words -= words;
                    spare.next = block->next;
                    block->words = words | MEMORY_USED;
                    block->next = (MemoryBlock *)((char *)block + ((words + 2) << 2));
                    *block->next = spare;
                }
                LastAllocation = block + 1;
                memcpy(LastAllocation, allocation, words << 2);
                vfree(allocation);
                return LastAllocation;
            }
            if (block->next == header)
            {
                spare.words = block->words;
                spare.next = header->next;
                if (header->next != 0 && !(header->next->words & MEMORY_USED))
                {
                    spare.words += 2 + header->next->words;
                    spare.next = header->next->next;
                }
                block->words = words | MEMORY_USED;
                block->next = (MemoryBlock *)((char *)block + ((words + 2) << 2));
                LastAllocation = block + 1;
                memcpy(LastAllocation, allocation, words << 2);
                *block->next = spare;
                return LastAllocation;
            }
        }
    }
    return allocation;
}
