#ifndef TENCHU2_MEMORY_H
#define TENCHU2_MEMORY_H

typedef struct MemoryBlock {
    struct MemoryBlock *next;
    unsigned int words;
} MemoryBlock;

#define MEMORY_BASE ((MemoryBlock *)0x80141000)
#define MEMORY_CAPACITY 0x2ebfe
#define MEMORY_USED 0x80000000u
#define MEMORY_SIZE_MASK 0x7fffffffu
#define MEMORY_SPLIT_SLACK 5

extern void *LastAllocation;
extern char OutOfMemoryMessage[];
void SystemOut(char *message);

void *valloc(unsigned int bytes);
void *vrealloc(void *allocation, unsigned int bytes);
void *vfree(void *allocation);
int vsize(void *allocation);
void *vmemoryGC(void *allocation);

#endif
