#include <stdio.h>

int maximum(int a, int b) {
    if (a > b)
        return a;
    return b;
}

int main() {
    int x, y, big;
    printf("Enter two numbers:\n");
    scanf("%d %d", &x, &y);
    big = maximum(x, y);
    printf("Maximum = %d", big);
    return 0;
}
