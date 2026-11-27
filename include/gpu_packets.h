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

typedef struct DR_STP {
    unsigned long tag;
    unsigned long code[2];
} DR_STP;

typedef struct DR_MODE {
    unsigned long tag;
    unsigned long code[2];
} DR_MODE;

typedef struct DR_MOVE {
    unsigned long tag;
    unsigned long code[5];
} DR_MOVE;

int MargePrim(void *first, void *second);
void SetDrawStp(DR_STP *packet, int enabled);
void SetDrawMove(DR_MOVE *packet, RECT *rectangle, int x, int y);
void SetDrawMode(DR_MODE *packet, int draw_in_display, int dither, int tpage, RECT *window);

#define getTPage(mode, blend, x, y) \
    ((((mode) & 3) << 7) | (((blend) & 3) << 5) | \
     (((y) & 0x100) >> 4) | (((x) & 0x3ff) >> 6) | (((y) & 0x200) << 2))

#define getClut(x, y) (((y) << 6) | (((x) >> 4) & 0x3f))
#define setUV4(p, u_0, v_0, u_1, v_1, u_2, v_2, u_3, v_3) \
    (p)->u0 = (u_0), (p)->v0 = (v_0), (p)->u1 = (u_1), (p)->v1 = (v_1), \
    (p)->u2 = (u_2), (p)->v2 = (v_2), (p)->u3 = (u_3), (p)->v3 = (v_3)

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
#define setSprt8(p) setlen((p), GPU_PACKET_LENGTH(SPRT_8)), setcode((p), 0x74)
#define setLineF2(p) setlen((p), GPU_PACKET_LENGTH(LINE_F2)), setcode((p), 0x40)
#define setLineF3(p) setlen((p), GPU_PACKET_LENGTH(LINE_F3)), \
    setcode((p), 0x48), (p)->pad = 0x55555555
#define setLineG2(p) setlen((p), GPU_PACKET_LENGTH(LINE_G2)), setcode((p), 0x50)
#define setPolyF3(p) setlen((p), GPU_PACKET_LENGTH(POLY_F3)), setcode((p), 0x20)
#define setPolyF4(p) setlen((p), GPU_PACKET_LENGTH(POLY_F4)), setcode((p), 0x28)
#define setPolyG4(p) setlen((p), GPU_PACKET_LENGTH(POLY_G4)), setcode((p), 0x38)
#define setPolyFT4(p) setlen((p), GPU_PACKET_LENGTH(POLY_FT4)), setcode((p), 0x2c)
#define setPolyGT3(p) setlen((p), GPU_PACKET_LENGTH(POLY_GT3)), setcode((p), 0x34)
#define setPolyGT4(p) setlen((p), GPU_PACKET_LENGTH(POLY_GT4)), setcode((p), 0x3c)
#define setDrawTPage(p, dfe, dtd, tpage) \
    setlen((p), GPU_PACKET_LENGTH(DR_TPAGE)), \
    (p)->code[0] = 0xe1000000 | ((dtd) ? 0x0200 : 0) | \
                  ((dfe) ? 0x0400 : 0) | ((tpage) & 0x9ff)

#define setXY4(p, x_0, y_0, x_1, y_1, x_2, y_2, x_3, y_3) \
    (p)->x0 = (x_0), (p)->y0 = (y_0), (p)->x1 = (x_1), (p)->y1 = (y_1), \
    (p)->x2 = (x_2), (p)->y2 = (y_2), (p)->x3 = (x_3), (p)->y3 = (y_3)
#define setXYWH(p, x, y, w, h) \
    setXY4((p), (x), (y), (x) + (w), (y), \
           (x), (y) + (h), (x) + (w), (y) + (h))

#endif
