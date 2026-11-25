#include "gte_normalize_math.h"

/* The SDK uses trapping ADD for its two square sums. Retaining the actual
 * arithmetic instruction preserves overflow exceptions without a new guard. */
static inline long AddSquaredComponents(long first, long second)
{
    long sum;
    __asm__("add %0, %1, %2" : "=r"(sum) : "r"(first), "r"(second));
    return sum;
}

/* Arithmetic companion: the GTE takes signed low halfwords even for VECTOR
 * inputs. All components and the table sample precede every output store. */
static inline long NormalizeComponents(long x, long y, long z, VECTOR *result)
{
    long sum = AddSquaredComponents(x * x, y * y);
    int leading, exponent;
    long factor;

    sum = AddSquaredComponents(sum, z * z);
    leading = LeadingSignBits(sum) & ~1;
    exponent = ((31 - leading) >> 1) & 31;
    /* Zero deliberately reads the table's unchecked -64 neighbor. */
    factor = SdkInvSquareRootTable[RootTableIndex(sum, leading)];
    result->vx = (x * factor) >> exponent;
    result->vy = (y * factor) >> exponent;
    result->vz = (z * factor) >> exponent;
    return sum;
}

long VectorNormal(VECTOR *input, VECTOR *output)
{
    VECTOR result;
    long sum = NormalizeComponents((short)input->vx, (short)input->vy,
                                   (short)input->vz, &result);
    output->vx = result.vx;
    output->vy = result.vy;
    output->vz = result.vz;
    return sum;
}

long VectorNormalS(VECTOR *input, SVECTOR *output)
{
    VECTOR result;
    long sum = NormalizeComponents((short)input->vx, (short)input->vy,
                                   (short)input->vz, &result);
    output->vx = result.vx;
    output->vy = result.vy;
    output->vz = result.vz;
    return sum;
}

long VectorNormalSS(SVECTOR *input, SVECTOR *output)
{
    VECTOR result;
    long sum = NormalizeComponents(input->vx, input->vy, input->vz, &result);
    output->vx = result.vx;
    output->vy = result.vy;
    output->vz = result.vz;
    return sum;
}
