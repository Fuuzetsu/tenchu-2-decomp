#ifndef TENCHU2_SCRATCHPAD_H
#define TENCHU2_SCRATCHPAD_H

/* Retail T2 reserves 24 bytes below the saved stack pointer for calls.
 * The stack must be restored before accessing the caller's locals/epilogue.
 * See SOURCES.md for the reviewed instructions and SetSpadStack reference. */
#define SetScratchpadStack(top) \
    do { \
        __asm__ volatile("move $8,%0" : : "r"(top) : "$8", "memory"); \
        __asm__ volatile("sw $29,0($8)" : : : "$8", "memory"); \
        __asm__ volatile("addiu $8,$8,-24" : : : "$8", "memory"); \
        __asm__ volatile("move $29,$8" : : : "$8", "memory"); \
    } while (0)

#define ResetScratchpadStack() \
    do { \
        __asm__ volatile("addiu $29,$29,24" : : : "$29", "memory"); \
        __asm__ volatile("lw $29,0($29)" : : : "$29", "memory"); \
    } while (0)

#endif
