#include "movie_stream.h"

void GameMovieDecodeCallback(void)
{
    int image;
    RECT rectangle;
    DRAWENV draw;

    if (GameMovieDecoder.rgb24 && StCdIntrFlag) {
        StCdInterrupt();
        StCdIntrFlag = 0;
    }
    image = GameMovieDecoder.image_index;
    rectangle = GameMovieDecoder.slice;
    GameMovieDecoder.image_index = GameMovieDecoder.image_index ^ 1;
    GameMovieDecoder.slice.x += GameMovieDecoder.slice.w;
    if (GameMovieDecoder.slice.x < GameMovieDecoder.frame.x + GameMovieDecoder.frame.w) {
        DecDCTout((unsigned long *)GameMovieDecoder.image[GameMovieDecoder.image_index],
            GameMovieDecoder.slice.w * (((GameMovieDecoder.slice.h - 1) / MOVIE_MACROBLOCK_PIXELS + 1) * MOVIE_MACROBLOCK_PIXELS) / 2);
    } else {
        GameMovieDecoder.done = 1;
        GameMovieDecoder.slice.x = GameMovieDecoder.frame.x;
        GameMovieDecoder.slice.y = GameMovieDecoder.frame.y;
    }
    GetDrawEnv(&draw);
    rectangle.x += draw.ofs[0];
    rectangle.y += draw.ofs[1];
    if (!GameMovieSuppressUpload)
        LoadImage(&rectangle, (unsigned long *)GameMovieDecoder.image[image]);
}
