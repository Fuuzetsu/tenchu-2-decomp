#include "memory.h"

void *memcpy(void *destination, const void *source, unsigned int size);

void *valloc(unsigned int bytes)
{
    MemoryBlock spare;
    MemoryBlock *block;

    /* LastAllocation doubles as the initialization flag. Clearing it discards
     * the old heap on the next allocation; frees do not clear it. */
    if (LastAllocation == 0)
    {
        spare.next = 0;
        spare.words = MEMORY_CAPACITY_WORDS;
        memcpy(MEMORY_BASE, &spare, sizeof(spare));
    }
    bytes = (bytes >> MEMORY_WORD_SHIFT) + ((bytes & MEMORY_WORD_MASK) != 0);
    for (block = MEMORY_BASE; block != 0; block = block->next)
    {
        if (!(block->words & MEMORY_USED) && (int)bytes <= (int)block->words)
        {
            if (block->words - bytes < MEMORY_SPLIT_SLACK)
                block->words |= MEMORY_USED;
            else
            {
                spare.words = block->words - MEMORY_HEADER_WORDS;
                spare.words -= bytes;
                spare.next = block->next;
                block->words = bytes | MEMORY_USED;
                block->next = (MemoryBlock *)((char *)block +
                    ((bytes + MEMORY_HEADER_WORDS) << MEMORY_WORD_SHIFT));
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
    bytes = (bytes >> MEMORY_WORD_SHIFT) + ((bytes & MEMORY_WORD_MASK) != 0);
    if (bytes == 0)
        return vfree(allocation);
    block = (MemoryBlock *)allocation - 1;
    old_words = block->words & MEMORY_SIZE_MASK;
    if (old_words >= (int)bytes)
    {
        if (old_words - bytes < MEMORY_SPLIT_SLACK)
            return LastAllocation = allocation;
        spare.words = old_words - MEMORY_HEADER_WORDS;
        spare.words -= bytes;
        spare.next = block->next;
        if (block->next != 0 && !(block->next->words & MEMORY_USED))
        {
            spare.words += MEMORY_HEADER_WORDS + block->next->words;
            spare.next = block->next->next;
        }
        block->words = bytes | MEMORY_USED;
        block->next = (MemoryBlock *)((char *)block +
            ((bytes + MEMORY_HEADER_WORDS) << MEMORY_WORD_SHIFT));
        *block->next = spare;
    }
    else
    {
        if (block->next != 0 && !(block->next->words & MEMORY_USED))
        {
            next_capacity = block->next->words + MEMORY_HEADER_WORDS;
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
                    block->next = (MemoryBlock *)((char *)block +
                        ((bytes + MEMORY_HEADER_WORDS) << MEMORY_WORD_SHIFT));
                    *block->next = spare;
                }
                return LastAllocation = block + 1;
            }
        }
        replacement = valloc(bytes << MEMORY_WORD_SHIFT);
        memcpy(replacement, allocation, old_words << MEMORY_WORD_SHIFT);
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
                previous->words += MEMORY_HEADER_WORDS + block->words;
                previous->next = block->next;
                block = previous;
            }
            if (block->next != 0 && !(block->next->words & MEMORY_USED))
            {
                block->words += MEMORY_HEADER_WORDS + block->next->words;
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

    /* The allocation flag shifts away with the original word-to-byte shift. */
    if (allocation != 0)
        size = ((MemoryBlock *)allocation - 1)->words << MEMORY_WORD_SHIFT;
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
                    spare.words = block->words - MEMORY_HEADER_WORDS;
                    spare.words -= words;
                    spare.next = block->next;
                    block->words = words | MEMORY_USED;
                    block->next = (MemoryBlock *)((char *)block +
                        ((words + MEMORY_HEADER_WORDS) << MEMORY_WORD_SHIFT));
                    *block->next = spare;
                }
                LastAllocation = block + 1;
                memcpy(LastAllocation, allocation, words << MEMORY_WORD_SHIFT);
                vfree(allocation);
                return LastAllocation;
            }
            if (block->next == header)
            {
                /* Keep the original forward memcpy for this overlapping move.
                 * Publish the new free header only after copying the payload. */
                spare.words = block->words;
                spare.next = header->next;
                if (header->next != 0 && !(header->next->words & MEMORY_USED))
                {
                    spare.words += MEMORY_HEADER_WORDS + header->next->words;
                    spare.next = header->next->next;
                }
                block->words = words | MEMORY_USED;
                block->next = (MemoryBlock *)((char *)block +
                    ((words + MEMORY_HEADER_WORDS) << MEMORY_WORD_SHIFT));
                LastAllocation = block + 1;
                memcpy(LastAllocation, allocation, words << MEMORY_WORD_SHIFT);
                *block->next = spare;
                return LastAllocation;
            }
        }
    }
    return allocation;
}
