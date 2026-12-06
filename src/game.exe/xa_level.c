#include "audio.h"

int abs(int value);

enum {
    XA_DECODE_HALF_SAMPLES = SPU_DECODE_CHANNEL_SAMPLES / 2,
    XA_LEVEL_WINDOW_SAMPLES = 64,
    XA_LEVEL_SAMPLE_STRIDE = 4,
    XA_LEVEL_DIVISOR = 1024,
    XA_LEVEL_MAX = 99
};

short GetXaSignalLevel(void)
{
    int sample_offset, index, level;

    /* Sample sixteen values from the selected half of the left CD channel.
     * The SDK's return value is used without validation. */
    sample_offset = (1 - SpuReadDecodedData(&XaDecodedSamples, SPU_DECODE_CD_ONLY)) *
        XA_DECODE_HALF_SAMPLES;
    level = 0;
    for (index = 0; index < XA_LEVEL_WINDOW_SAMPLES; index += XA_LEVEL_SAMPLE_STRIDE)
        level += abs(XaDecodedSamples.cd_left[sample_offset + index]);
    level /= XA_LEVEL_DIVISOR;
    return level < XA_LEVEL_MAX ? (short)level : XA_LEVEL_MAX;
}
