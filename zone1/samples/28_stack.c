#include <stdio.h>

int stack[10];
int top = -1;

void push(int value) {
    top++;
    stack[top] = value;
}

int pop() {
    int value = stack[top];
    top--;
    return value;
}

int main() {
    int n, i, x;
    printf("Enter the count:\n");
    scanf("%d", &n);
    if (n < 1 || n > 10)
        return 0;
    printf("Enter the numbers:\n");
    for (i = 0; i < n; i++) {
        scanf("%d", &x);
        push(x);
    }
    while (top >= 0) {
        x = pop();
        printf("%d ", x);
    }
    return 0;
}
