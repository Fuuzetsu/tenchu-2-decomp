#include "geometry.h"

/* Unit rotation in 12-bit fixed point, with no translation. */
MATRIX IdentityMatrix = {
    {{4096, 0, 0}, {0, 4096, 0}, {0, 0, 4096}},
    {0, 0, 0}
};
