#include "actor_ai.h"

int IsInsideOpenRange(int value, int lower, int upper)
{
    if (value > lower && value < upper)
        return 1;
    return 0;
}
