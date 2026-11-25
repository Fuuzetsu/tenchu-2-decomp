#include "gte_normalize_math.h"

/* Arithmetic companion to the handwritten SDK body. GTE register side effects
 * remain in the reviewed assembly, separately from this scalar calculation. */
long SquareRoot0(long value)
{
    int leading = LeadingSignBits(value);
    int exponent;
    long mantissa;

    if (leading == 32)
        return 0;
    leading &= ~1;
    exponent = (31 - leading) >> 1;
    mantissa = SdkSquareRootTable[RootTableIndex(value, leading)];
    return ((unsigned long)mantissa << exponent) >> 12;
}
