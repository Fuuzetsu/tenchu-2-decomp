#include "model.h"

/* The first unrelocated model sees this sentinel and initializes both banks.
 * These are mutable color lookup tables, not a precomputed grayscale palette. */
unsigned int ModelColorTables[2][256] = {{0xff}};
