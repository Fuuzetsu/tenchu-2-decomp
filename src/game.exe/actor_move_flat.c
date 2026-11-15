#include "actor_ai.h"

void GetFlatMoveSpeed(SVECTOR *vector, short rotation, short forward, short side)
{
    GetMoveSpeed(vector, forward, side, rotation);
    vector->vy = 0;
}
