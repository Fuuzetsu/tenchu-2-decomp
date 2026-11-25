#include "geometry.h"

/* Preserve the SDK's mixed-width, interleaved reads/stores. Copying the input
 * first or assigning nine coefficients independently changes partial aliases.
 * Only the rotation is transposed; padding and translation are retained. */
MATRIX *TransposeMatrix(MATRIX *matrix, MATRIX *output)
{
    volatile unsigned long *input_words = (volatile unsigned long *)matrix;
    volatile unsigned long *output_words = (volatile unsigned long *)output;
    volatile short *input_halves = (volatile short *)matrix;
    volatile short *output_halves = (volatile short *)output;
    unsigned long first, second, third, fourth;
    short last;

    first = input_words[0];
    second = input_words[1];
    output_words[1] = first;
    output_words[0] = second;
    output_halves[0] = first;
    third = input_words[2];
    fourth = input_words[3];
    output_words[3] = third;
    output_words[2] = fourth;
    output_halves[6] = second;
    output_halves[4] = third;
    last = input_halves[8];
    output_halves[2] = fourth;
    output_halves[8] = last;
    return output;
}
