#ifndef TENCHU2_GEOMETRY_H
#define TENCHU2_GEOMETRY_H

/* PsyQ ABI declarations, adapted from tenchu-decomp; see SOURCES.md. */
typedef struct {
    long vx, vy, vz, pad;
} VECTOR;

typedef struct {
    short vx, vy, vz, pad;
} SVECTOR;

typedef struct {
    unsigned char r, g, b, cd;
} CVECTOR;

typedef struct {
    short m[3][3];
    long t[3];
} MATRIX;

/* PsyQ LIBGTE's component-assignment macro. */
#define setVector(v, x, y, z) \
    (v)->vx = (x), (v)->vy = (y), (v)->vz = (z)

long ratan2(long y, long x);
int rsin(int angle);
int rcos(int angle);
long SquareRoot0(long value);
long VectorNormal(VECTOR *input, VECTOR *output);
long VectorNormalS(VECTOR *input, SVECTOR *output);
long VectorNormalSS(SVECTOR *input, SVECTOR *output);
VECTOR *Square0(VECTOR *input, VECTOR *output);
MATRIX *RotMatrixYXZ(SVECTOR *rotation, MATRIX *matrix);
MATRIX *RotMatrixZYX(SVECTOR *rotation, MATRIX *matrix);
void SetRotMatrix(MATRIX *matrix);
void SetTransMatrix(MATRIX *matrix);
SVECTOR *ApplyMatrixSV(MATRIX *matrix, SVECTOR *input, SVECTOR *output);
VECTOR *ApplyMatrixLV(MATRIX *matrix, VECTOR *input, VECTOR *output);
void RotTrans(SVECTOR *input, VECTOR *output, long *flags);
long RotTransPers3(SVECTOR *a, SVECTOR *b, SVECTOR *c,
                   long *xy0, long *xy1, long *xy2, long *perspective, long *flags);
long RotTransPers4(SVECTOR *a, SVECTOR *b, SVECTOR *c, SVECTOR *d,
                   long *xy0, long *xy1, long *xy2, long *xy3,
                   long *perspective, long *flags);
void PushMatrix(void);
/* The SDK ignores arguments; the event camera caller supplies one. */
void PopMatrix();
void OuterProduct12(VECTOR *a, VECTOR *b, VECTOR *result);
MATRIX *RotMatrixX(long angle, MATRIX *matrix);
MATRIX *MulMatrix(MATRIX *matrix, MATRIX *right);
MATRIX *MulMatrix2(MATRIX *parent, MATRIX *local);
MATRIX *TransposeMatrix(MATRIX *matrix, MATRIX *transpose);
extern MATRIX IdentityMatrix;

void GetVectorRotation(VECTOR *start, VECTOR *end, int *rx, int *ry);
void RotateVectorS(SVECTOR *vector, int rx, int ry, int rz);
long GetVectorLength(long dx, long dy, long dz);
int VectorCosineS(SVECTOR *first, SVECTOR *second);
void GetMoveSpeed(SVECTOR *vector, short forward, short side, short rotation);
void GetMoveVector(VECTOR *vector, short forward, short side, short rotation);
int GetHorizontalDistance(VECTOR *start, VECTOR *end);
int GetHorizontalDistanceAndDirection(VECTOR *start, VECTOR *end,
                                      short rotation, short *direction);
short GetDirection(long dx, long dz, long rotation);
VECTOR *GetVectorDifference(VECTOR *start, VECTOR *end);
extern VECTOR VectorDifference;
int ClampInt(int minimum, int maximum, int value);

#endif
