#include <stdio.h>

int main() {
    int n, key, i, found = 0;

    printf("Enter the count:\n");
    scanf("%d", &n);
    if (n < 1 || n > 20) {
        printf("Count must be 1 to 20");
        return 0;
    }
    int a[20];

    printf("Enter the numbers:\n");
    for (i = 0; i < n; i++)
        scanf("%d", &a[i]);

    printf("Enter the number to search:\n");
    scanf("%d", &key);

    for (i = 0; i < n; i++) {
        if (a[i] == key) {
            printf("Found at position %d", i + 1);
            found = 1;
            break;
        }
    }

    if (!found)
        printf("Not Found");

    return 0;
}
