#ifndef TENCHU2_BOOT_H
#define TENCHU2_BOOT_H

extern char BootMovieModulePath[], BootAcquireMoviePath[], BootActivisionMoviePath[];
extern char BootLogoPath[];

void ClearBootScreen(void);
void RunBootMovie(char *path, int frames);
void ShowBootLogo(void);

#endif
