/* Added by Zone 1 when compiling. It stops the program at the line that needs input,
   instead of letting it carry on with 0 or a random value.
   Exit code 213 = waiting for input, 214 = wrong kind of input.               */
#include <stdio.h>
#include <stdlib.h>

#define scanf(...) ({                                                        \
    int viz_got = scanf(__VA_ARGS__);                                        \
    int viz_want = sizeof((const void *[]){__VA_ARGS__}) / sizeof(void *) - 1; \
    if (viz_got < viz_want) exit(feof(stdin) ? 213 : 214);                   \
    viz_got; })

#define fgets(buf, size, stream) ({                                          \
    char *viz_line = fgets(buf, size, stream);                               \
    if (viz_line == NULL && (stream) == stdin) exit(213);                    \
    viz_line; })

#define getchar() ({                                                         \
    int viz_ch = getchar();                                                  \
    if (viz_ch == EOF) exit(213);                                            \
    viz_ch; })
