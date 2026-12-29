#include <stdio.h>

int main() {
    int r, col, i, j;

    printf("Enter rows and columns:\n");
    scanf("%d %d", &r, &col);
    if (r < 1 || r > 5 || col < 1 || col > 5) {
        printf("Sizes must be 1 to 5");
        return 0;
    }
    int a[r][col], b[r][col], c[r][col];

    printf("Enter the first matrix:\n");
    for (i = 0; i < r; i++)
        for (j = 0; j < col; j++)
            scanf("%d", &a[i][j]);

    printf("Enter the second matrix:\n");
    for (i = 0; i < r; i++)
        for (j = 0; j < col; j++)
            scanf("%d", &b[i][j]);

    for (i = 0; i < r; i++)
        for (j = 0; j < col; j++)
            c[i][j] = a[i][j] + b[i][j];

    for (i = 0; i < r; i++) {
        for (j = 0; j < col; j++)
            printf("%d ", c[i][j]);
        printf("\n");
    }

    return 0;
}
