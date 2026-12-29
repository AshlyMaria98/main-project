#include <stdio.h>

int main() {
    char str[50];
    int length = 0;
    printf("Enter a word:\n");
    scanf("%49s", str);
    while (str[length] != '\0')
        length++;
    printf("Length = %d", length);
    return 0;
}
