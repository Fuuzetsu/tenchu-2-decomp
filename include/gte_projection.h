#ifndef TENCHU2_GTE_PROJECTION_H
#define TENCHU2_GTE_PROJECTION_H

#include "geometry.h"

/* SDK entry leaves the projected XY triple in the GTE data registers. */
void ProjectThreeVerticesGte(SVECTOR *first, SVECTOR *second, SVECTOR *third);
void ProjectVertexGte(SVECTOR *point);

#define StoreGteScreenPoint(target) __asm__ volatile ( \
    "swc2 $14,0(%0)\n" \
    : : "r" (target) : "memory")

#define StoreGteScreenTriple(target) __asm__ volatile ( \
    "swc2 $12,0(%0)\n" \
    "swc2 $13,4(%0)\n" \
    "swc2 $14,8(%0)\n" \
    : : "r" (target) : "memory")

#endif
