#ifndef TENCHU2_GPU_PACKETS_H
#define TENCHU2_GPU_PACKETS_H

#include "graphics.h"

/* PsyQ DMA tags and packet construction macros. */
typedef struct P_TAG {
    unsigned int addr : 24;
    unsigned int len : 8;
    unsigned char r0, g0, b0, code;
} P_TAG;

typedef struct DR_TPAGE {
    unsigned long tag;
    unsigned long code[1];
} DR_TPAGE;

#define getTPage(mode, blend, x, y) \
    ((((mode) & 3) << 7) | (((blend) & 3) << 5) | \
     (((y) & 0x100) >> 4) | (((x) & 0x3ff) >> 6) | (((y) & 0x200) << 2))

#define setlen(p, length) (((P_TAG *)(p))->len = (unsigned char)(length))
#define setcode(p, command) (((P_TAG *)(p))->code = (unsigned char)(command))
#define getcode(p) (((P_TAG *)(p))->code)
#define setaddr(p, address) (((P_TAG *)(p))->addr = (unsigned long)(address))
#define getaddr(p) (((P_TAG *)(p))->addr)
#define addPrim(ot, p) setaddr((p), getaddr(ot)), setaddr((ot), (p))
#define setSemiTrans(p, enabled) \
    ((enabled) ? setcode((p), getcode(p) | 2) : setcode((p), getcode(p) & ~2))

#define GPU_PACKET_LENGTH(type) ((sizeof(type) - sizeof(unsigned long)) / 4)
#define setTile1(p) setlen((p), GPU_PACKET_LENGTH(TILE_1)), setcode((p), 0x68)
#define setTile(p) setlen((p), GPU_PACKET_LENGTH(TILE)), setcode((p), 0x60)
#define setLineG2(p) setlen((p), GPU_PACKET_LENGTH(LINE_G2)), setcode((p), 0x50)
#define setPolyF4(p) setlen((p), GPU_PACKET_LENGTH(POLY_F4)), setcode((p), 0x28)
#define setPolyFT4(p) setlen((p), GPU_PACKET_LENGTH(POLY_FT4)), setcode((p), 0x2c)
#define setPolyGT4(p) setlen((p), GPU_PACKET_LENGTH(POLY_GT4)), setcode((p), 0x3c)
#define setDrawTPage(p, dfe, dtd, tpage) \
    setlen((p), GPU_PACKET_LENGTH(DR_TPAGE)), \
    (p)->code[0] = 0xe1000000 | ((dtd) ? 0x0200 : 0) | \
                  ((dfe) ? 0x0400 : 0) | ((tpage) & 0x9ff)

#endif
