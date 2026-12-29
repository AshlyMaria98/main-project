#include <stdio.h>
#include <string.h>

int main() {
    char first[50], second[50], copy[50];
    int result;
    printf("Enter the first word:\n");
    scanf("%49s", first);
    printf("Enter the second word:\n");
    scanf("%49s", second);
    strcpy(copy, first);
    result = strcmp(copy, second);
    printf("Copy = %s\n", copy);
    if (result == 0)
        printf("Same");
    else
        printf("Different");
    return 0;
}
