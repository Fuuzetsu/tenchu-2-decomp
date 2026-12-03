#ifndef TENCHU2_SAVE_COPY_H
#define TENCHU2_SAVE_COPY_H

/* Card payloads use sixteen-byte transfers followed by an eight-byte tail.
 * Byte blocks retain support for unaligned allocation addresses. */
typedef struct SaveAlignedCopyBlock {
    unsigned int words[4];
} SaveAlignedCopyBlock;

typedef struct SaveUnalignedCopyBlock {
    unsigned char bytes[16];
} SaveUnalignedCopyBlock;

typedef struct SaveCopyTail {
    unsigned char bytes[8];
} SaveCopyTail;

#endif
