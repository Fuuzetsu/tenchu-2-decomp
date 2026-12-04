#ifndef TENCHU2_MEMORY_H
#define TENCHU2_MEMORY_H

typedef struct MemoryBlock {
    struct MemoryBlock *next;
    /* Payload words, excluding this header; the high bit marks allocation. */
    unsigned int words;
} MemoryBlock;

#define MEMORY_USED 0x80000000u
#define MEMORY_SIZE_MASK 0x7fffffffu
enum {
    MEMORY_WORD_SHIFT = 2,
    MEMORY_WORD_MASK = 3,
    MEMORY_HEADER_WORDS = 2,
    /* A split must leave the header plus at least three payload words. */
    MEMORY_SPLIT_SLACK = 5
};

extern void *LastAllocation;
extern char OutOfMemoryMessage[];
void SystemOut(char *message);

void *valloc(unsigned int bytes);
void *vrealloc(void *allocation, unsigned int bytes);
void *vfree(void *allocation);
int vsize(void *allocation);
void *vmemoryGC(void *allocation);

#endif
