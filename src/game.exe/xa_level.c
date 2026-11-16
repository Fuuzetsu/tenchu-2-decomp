#include "audio.h"

int abs(int value);

short GetXaSignalLevel(void)
{
    int half, index, level;

    half = (1 - SpuReadDecodedData(XaDecodedSamples, SPU_DECODE_CD_ONLY)) * 256;
    level = 0;
    for (index = 0; index < 64; index += 4)
        level += abs(XaDecodedSamples[half + index]);
    level /= 1024;
    return level < 99 ? (short)level : 99;
}
