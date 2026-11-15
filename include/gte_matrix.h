#ifndef TENCHU2_GTE_MATRIX_H
#define TENCHU2_GTE_MATRIX_H

/* Retail SDK inline matrix loads, using the GTE's control-register interface. */
#define LoadGteTranslation(matrix) __asm__ volatile ( \
    "lw $12,20(%0)\n" \
    "lw $13,24(%0)\n" \
    "ctc2 $12,$5\n" \
    "lw $14,28(%0)\n" \
    "ctc2 $13,$6\n" \
    "ctc2 $14,$7\n" \
    : : "r" (matrix) : "$12", "$13", "$14", "memory")

#define LoadGteRotation(matrix) __asm__ volatile ( \
    "lw $12,0(%0)\n" \
    "lw $13,4(%0)\n" \
    "ctc2 $12,$0\n" \
    "ctc2 $13,$1\n" \
    "lw $12,8(%0)\n" \
    "lw $13,12(%0)\n" \
    "lw $14,16(%0)\n" \
    "ctc2 $12,$2\n" \
    "ctc2 $13,$3\n" \
    "ctc2 $14,$4\n" \
    : : "r" (matrix) : "$12", "$13", "$14", "memory")

#endif
