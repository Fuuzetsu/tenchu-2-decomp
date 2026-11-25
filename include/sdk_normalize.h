#ifndef TENCHU2_SDK_NORMALIZE_H
#define TENCHU2_SDK_NORMALIZE_H

#include "geometry.h"

/* Samples for normalized squared magnitudes 64..255. The original signed
 * lookup is unchecked, including the neighboring-table reads for negatives. */
extern short SdkSquareRootTable[192];
extern short SdkInvSquareRootTable[192];
long InvSquareRoot(long value, long *mantissa, long *exponent);

#endif
