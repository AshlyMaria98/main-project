#include <stdio.h>

int main() {
    int n, key, low = 0;
    int high, mid, i;

    printf("Enter the count:\n");
    scanf("%d", &n);
    if (n < 1 || n > 20) {
        printf("Count must be 1 to 20");
        return 0;
    }
    int a[20];

    printf("Enter the sorted numbers:\n");
    for (i = 0; i < n; i++)
        scanf("%d", &a[i]);

    printf("Enter the number to search:\n");
    scanf("%d", &key);
    high = n - 1;

    while (low <= high) {
        mid = (low + high) / 2;

        if (a[mid] == key) {
            printf("Found at position %d", mid + 1);
            return 0;
        } else if (a[mid] < key) {
            low = mid + 1;
        } else {
            high = mid - 1;
        }
    }

    printf("Not Found");
    return 0;
}
