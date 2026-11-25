#include "sdk_sprite.h"

/* Complete 152-byte draft; register allocation and scheduling still differ. */
int printf(const char *format, ...);

unsigned long *GsLinkPacket(unsigned long *packet, GsOT *ot,
                            unsigned short priority, unsigned char length)
{
    int index = priority - ot->offset;
    GsOT_TAG *tag;

    if (index < 0)
        printf(SdkPacketPriorityError);
    /* A warning does not clamp the index. Reload the table after printf, and
     * keep the separate tag/length stores for overlapping packet storage. */
    tag = &ot->org[index];
    *packet = *(unsigned long *)tag;
    ((GsOT_TAG *)packet)->num = length;
    *(unsigned long *)tag = (unsigned long)packet;
    tag->num = 0;
    return packet + length + 1;
}
