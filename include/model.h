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
    /* pad is the collision slot for ordinary parts; the root uses it as Y scale. */
    SVECTOR rotation;
} ModelPart;

enum {
    MODEL_PARENT_ROOT = -1,
    MODEL_HEADER_RELOCATED = 0x8000,
    MODEL_FACE_BLEND_MASK = 0x60,
    MODEL_FACE_FORCE_OPAQUE = 0x8000
};

typedef struct ModelPartHeader {
    short x, y, z, parent;
    unsigned int vertex_count;
    /* Batched projection uses the first vertex's unsigned pad as output index.
     * The software projector ignores that index and writes sequentially. */
    SVECTOR *vertices;
} ModelPartHeader;

typedef struct ModelFace {
    unsigned short palette;
    /* Blend bits select semitransparency; bit 15 forces opaque terrain faces. */
    short texture_page;
    unsigned char uv[4][2];
    unsigned char shade[4][2]; /* First byte indexes the model color bank. */
    short vertex_offset[4]; /* Byte offsets; any negative fourth offset is a triangle. */
} ModelFace;

typedef struct ModelHeader {
    unsigned int signature; /* Generated trial chunks reuse this as visibility. */
    short relocated; /* Loaders set bit 15; any nonzero value skips relocation. */
    short part_count;
    short vertex_count, face_count;
    ModelFace *faces;
    ModelPartHeader parts[1];
} ModelHeader;

typedef struct ModelInstance {
    ModelHeader *header;
    ModelPart root; /* root.rotation.pad scales motion root Y */
    ModelPart parts[1];
} ModelInstance;

enum {
    MODEL_COLOR_OBJECTS = 0,
    MODEL_COLOR_WORLD = 1,
    MODEL_COLOR_BANK_COUNT = 2,
    MODEL_COLOR_COUNT = 256,
    MODEL_COLOR_UNINITIALIZED = 0xff
};

/* Game fog TIMs store direct 24-bit RGB pixels after a 20-byte header.
 * Color-table consumers take only the first 256 triples, even in taller files. */
enum { MODEL_COLOR_TIM_RGB_OFFSET = 20 };

extern unsigned int ModelColorTables[MODEL_COLOR_BANK_COUNT][MODEL_COLOR_COUNT];
extern unsigned int SavedModelColorTables[MODEL_COLOR_BANK_COUNT][MODEL_COLOR_COUNT];
extern unsigned int *CurrentModelColors;
extern int ModelColorEffect;

void SetModelColorEffect(int mode);
unsigned int *SetModelColors(short bank, unsigned char *rgb);
ModelPart *InitModelPart(GsCOORDINATE2 *parent, ModelPart *part);
void UpdateModelPart(ModelPart *part);
void UpdateModelPartZYX(ModelPart *part);
ModelInstance *CreateModelInstance(ModelHeader *header);
void FreeModelInstance(ModelInstance *model);
void FreeOwnedModelPair(ModelInstance *models);
void SetModelFaceBlendMode3(ModelInstance *model, short enabled);
SVECTOR *GetModelDimensions(ModelInstance *model);
VECTOR *GetModelWorldPoint(GsCOORDINATE2 *coordinate, SVECTOR *offset);
SVECTOR *GetModelScreenPoint(GsCOORDINATE2 *coordinate, SVECTOR *offset);
extern SVECTOR ModelDimensions;
extern VECTOR ModelWorldPoint;
extern SVECTOR ModelScreenPoint;

void GsInitCoordinate2(GsCOORDINATE2 *parent, GsCOORDINATE2 *coordinate);
extern MATRIX GsIDMATRIX;
extern MATRIX GsWSMATRIX;
/* Coordinate/output records may alias this shared stamp. Preserve its reads. */
extern volatile unsigned long PSDCNT;
extern GsCOORDINATE2 *DSTACK[];
void GsGetLw(GsCOORDINATE2 *coordinate, MATRIX *matrix);
void GsGetLs(GsCOORDINATE2 *coordinate, MATRIX *matrix);
void GsMulCoord2(MATRIX *parent, MATRIX *local);
void GsMulCoord3(MATRIX *parent, MATRIX *local);
void GsSetLsMatrix(MATRIX *matrix);

#endif
