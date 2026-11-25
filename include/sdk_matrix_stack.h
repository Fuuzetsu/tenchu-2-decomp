#ifndef TENCHU2_SDK_MATRIX_STACK_H
#define TENCHU2_SDK_MATRIX_STACK_H

/* The SDK cursor is a signed byte offset, not a matrix count. Its assembly
 * checks only the relevant end, so malformed offsets can reach neighboring
 * storage. Slots hold eight GTE control words, not C MATRIX records. */
typedef struct {
    long offset;
    unsigned long registers[20][8];
} SdkMatrixStackStorage;

typedef struct {
    char full[49];
    char empty[41];
} SdkMatrixStackErrors;

extern SdkMatrixStackStorage SdkMatrixStackState;
extern SdkMatrixStackErrors SdkMatrixErrors;
/* Both diagnostic paths share this return-address slot; they are not reentrant. */
extern unsigned long SdkMatrixSavedReturn;

#endif
