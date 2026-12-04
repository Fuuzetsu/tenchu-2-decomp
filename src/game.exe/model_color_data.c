#include "model.h"

/* The first unrelocated model sees this sentinel and initializes both banks.
 * These are mutable color lookup tables, not a precomputed grayscale palette. */
unsigned int ModelColorTables[MODEL_COLOR_BANK_COUNT][MODEL_COLOR_COUNT] = {{MODEL_COLOR_UNINITIALIZED}};
