#include <stdio.h>

int main() {
    int n, i;
    int fact = 1;

    printf("Enter n:\n");
    scanf("%d", &n);

    for (i = 1; i <= n; i++) {
        fact = fact * i;
    }

    printf("%d", fact);
    return 0;
}
