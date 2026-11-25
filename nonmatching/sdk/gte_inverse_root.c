#include "gte_normalize_math.h"

long InvSquareRoot(long value, long *mantissa, long *exponent)
{
    int leading = LeadingSignBits(value);
    long sample;

    if (leading == 32 || leading == 0)
        return -1;
    leading &= ~1;
    sample = SdkInvSquareRootTable[RootTableIndex(value, leading)];
    /* The table sample is captured before either store; aliased outputs leave
     * the mantissa, because the exponent is published first. */
    *exponent = (31 - leading) >> 1;
    *mantissa = sample;
    return 1;
}
