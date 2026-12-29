#include <stdio.h>

int main() {
    int n, i, j, min, temp;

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

    for (i = 0; i < n - 1; i++) {
        min = i;

        for (j = i + 1; j < n; j++) {
            if (a[j] < a[min])
                min = j;
        }

        temp = a[i];
        a[i] = a[min];
        a[min] = temp;
    }

    for (i = 0; i < n; i++)
        printf("%d ", a[i]);

    return 0;
}
