/* Included automatically by tracer.py (gcc -include viz_unbuf.h).
   Makes printf output appear immediately, so we can see WHEN each line prints. */
#include <stdio.h>
__attribute__((constructor)) static void _viz_unbuffer_stdout(void) {
    setvbuf(stdout, NULL, _IONBF, 0);
}
