#ifndef TENCHU2_MOVIE_H
#define TENCHU2_MOVIE_H

extern char GameMovieModulePath[], GameMoviePathFormat[];
extern int GameMovieFrameCounts[];

void OpenGameMovie(char *path, int rgb24);
int DecodeGameMovieFrame(void);
void CloseGameMovie(void);
void SetGameMovieVolume(short volume);

#endif
