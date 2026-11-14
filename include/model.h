#ifndef TENCHU2_MODEL_H
#define TENCHU2_MODEL_H

#include "geometry.h"

typedef struct GsCOORD2PARAM GsCOORD2PARAM;
typedef struct GsCOORDINATE2 GsCOORDINATE2;

struct GsCOORDINATE2 {
    unsigned long flg;
    MATRIX coord;
    MATRIX workm;
    GsCOORD2PARAM *param;
    GsCOORDINATE2 *super;
    GsCOORDINATE2 *sub;
};

typedef struct ModelPart {
    GsCOORDINATE2 coord;
    SVECTOR rotation;
} ModelPart;

/* Only the header/model fields used by motion playback are identified here. */
typedef struct ModelHeader {
    unsigned short unknown00, unknown02, unknown04;
    short part_count;
} ModelHeader;

typedef struct ModelInstance {
    ModelHeader *header;
    unsigned char unknown04[0x56];
    short root_height;
    ModelPart parts[1];
} ModelInstance;

void UpdateModelPart(ModelPart *part);

#endif
