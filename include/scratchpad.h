#ifndef TENCHU2_SCRATCHPAD_H
#define TENCHU2_SCRATCHPAD_H

/* Retail T2 reserves 24 bytes below the saved stack pointer for calls.
 * The stack must be restored before accessing the caller's locals/epilogue.
 * See SOURCES.md for the reviewed instructions and SetSpadStack reference. */
#define SetScratchpadStack(top) \
    __asm__ volatile("move $8,%0\n\t" \
                     "sw $29,0($8)\n\t" \
                     "addiu $8,$8,-24\n\t" \
                     "move $29,$8" : : "r"(top) : "$8", "memory")

#define ResetScratchpadStack() \
    __asm__ volatile("addiu $29,$29,24\n\t" \
                     "lw $29,0($29)" : : : "$29", "memory")

#endif
