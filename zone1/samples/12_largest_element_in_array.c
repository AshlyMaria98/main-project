#include <stdio.h>

int main() {
    int n, i, largest;

    printf("Enter the count:\n");
    scanf("%d", &n);
    if (n < 1 || n > 20) {
        printf("Count must be 1 to 20");
        return 0;
    }
    int a[20];

    printf("Enter the numbers:\n");
    for (i = 0; i < n; i++) {
        scanf("%d", &a[i]);
    }

    largest = a[0];

    for (i = 1; i < n; i++) {
        if (a[i] > largest) {
            largest = a[i];
        }
    }

    printf("Largest = %d", largest);
    return 0;
}
