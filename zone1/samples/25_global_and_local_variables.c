#include <stdio.h>
int total = 0;

void add(int value) {
    int count = 1;
    total = total + value;
    count = count + 1;
}

int main() {
    int n;
    printf("Enter a number:\n");
    scanf("%d", &n);
    add(n);
    add(n);
    printf("Global total = %d", total);
    return 0;
}
