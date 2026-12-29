#include <stdio.h>

int queue[10];
int front = 0;
int rear = -1;

void enqueue(int value) {
    rear++;
    queue[rear] = value;
}

int dequeue() {
    int value = queue[front];
    front++;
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
        enqueue(x);
    }
    while (front <= rear) {
        x = dequeue();
        printf("%d ", x);
    }
    return 0;
}
