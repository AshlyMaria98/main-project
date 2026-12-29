#include <stdio.h>
#include <string.h>

int main() {
    char str[100];
    int i;

    printf("Enter a string:\n");
    fgets(str, sizeof(str), stdin);
    str[strcspn(str, "\n")] = '\0';

    for (i = strlen(str) - 1; i >= 0; i--)
        printf("%c", str[i]);

    return 0;
}
