#include <stdio.h>

int main() {
    int n, i, sum = 0;
    float average;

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
        sum += a[i];
    }

    average = (float)sum / n;

    printf("Sum = %d\nAverage = %.2f", sum, average);
    return 0;
}
