#include <stdio.h>
int add(int a, int b) {
    return a + b;
}
int main() {
    int x, y;
    printf("Enter two numbers:\n");
    scanf("%d %d", &x, &y);
    int r = add(x, y);
    if (r > 10)
        printf("big");
    else
        printf("small");
    return 0;
}
