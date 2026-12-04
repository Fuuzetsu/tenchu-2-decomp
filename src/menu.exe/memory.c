/* MENU.EXE and SAVE.EXE share this heap below their own load addresses. */
#define MEMORY_BASE ((MemoryBlock *)0x80012000)
#define MEMORY_CAPACITY_WORDS 0x3a7fe

#include "../shared/memory.inc"
