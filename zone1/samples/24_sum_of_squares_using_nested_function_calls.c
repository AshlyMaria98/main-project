#include <stdio.h>

int square(int n) {
    return n * n;
}

int sum_of_squares(int a, int b) {
    int first = square(a);
    int second = square(b);
    return first + second;
}

int main() {
    int x, y, result;
    printf("Enter two numbers:\n");
    scanf("%d %d", &x, &y);
    result = sum_of_squares(x, y);
    printf("Result = %d", result);
    return 0;
}
