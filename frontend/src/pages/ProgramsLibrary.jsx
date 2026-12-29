
import { useState } from "react";
import "../App.css";

const programs = [
  {
    id: 1,
    name: "Hello World",
    level: "Beginner",
    description: "Print your first message in C.",
    code: `#include <stdio.h>

int main() {
    printf("Hello World");
    return 0;
}`
  },
  {
    id: 2,
    name: "Addition of Two Numbers",
    level: "Beginner",
    description: "Add two numbers using variables.",
    code: `#include <stdio.h>

int main() {
    int a, b, sum;
    printf("Enter two numbers:\\n");
    scanf("%d %d", &a, &b);
    sum = a + b;
    printf("Sum = %d", sum);
    return 0;
}`
  },
  {
    id: 3,
    name: "Even or Odd",
    level: "Beginner",
    description: "Check whether a number is even or odd.",
    code: `#include <stdio.h>

int main() {
    int num;
    printf("Enter a number:\\n");
    scanf("%d", &num);

    if (num % 2 == 0) {
        printf("Even");
    } else {
        printf("Odd");
    }

    return 0;
}`
  },
  {
    id: 4,
    name: "Largest of Three Numbers",
    level: "Beginner",
    description: "Find the largest among three numbers.",
    code: `#include <stdio.h>

int main() {
    int a, b, c;
    printf("Enter three numbers:\\n");
    scanf("%d %d %d", &a, &b, &c);

    if (a >= b && a >= c) {
        printf("%d", a);
    } else if (b >= a && b >= c) {
        printf("%d", b);
    } else {
        printf("%d", c);
    }

    return 0;
}`
  },
  {
    id: 5,
    name: "Factorial",
    level: "Beginner",
    description: "Calculate factorial using a loop.",
    code: `#include <stdio.h>

int main() {
    int n, i;
    int fact = 1;

    printf("Enter n:\\n");
    scanf("%d", &n);

    for (i = 1; i <= n; i++) {
        fact = fact * i;
    }

    printf("%d", fact);
    return 0;
}`
  },
  {
    id: 6,
    name: "Fibonacci Series",
    level: "Beginner",
    description: "Generate Fibonacci numbers.",
    code: `#include <stdio.h>

int main() {
    int n, i, a = 0, b = 1, c;

    printf("Enter the number of terms:\\n");
    scanf("%d", &n);

    for (i = 0; i < n; i++) {
        printf("%d ", a);
        c = a + b;
        a = b;
        b = c;
    }

    return 0;
}`
  },
  {
    id: 7,
    name: "Multiplication Table",
    level: "Beginner",
    description: "Print a multiplication table.",
    code: `#include <stdio.h>

int main() {
    int n, i;
    printf("Enter a number:\\n");
    scanf("%d", &n);

    for (i = 1; i <= 10; i++) {
        printf("%d x %d = %d\\n", n, i, n * i);
    }

    return 0;
}`
  },
  {
    id: 8,
    name: "Prime Number",
    level: "Beginner",
    description: "Check whether a number is prime.",
    code: `#include <stdio.h>

int main() {
    int n, i, prime = 1;
    printf("Enter a number:\\n");
    scanf("%d", &n);

    if (n <= 1) prime = 0;

    for (i = 2; i < n; i++) {
        if (n % i == 0) {
            prime = 0;
            break;
        }
    }

    if (prime)
        printf("Prime");
    else
        printf("Not Prime");

    return 0;
}`
  },
  {
    id: 9,
    name: "Reverse a Number",
    level: "Beginner",
    description: "Reverse the digits of a number.",
    code: `#include <stdio.h>

int main() {
    int n, digit, reverse = 0;
    printf("Enter a number:\\n");
    scanf("%d", &n);

    while (n != 0) {
        digit = n % 10;
        reverse = reverse * 10 + digit;
        n = n / 10;
    }

    printf("%d", reverse);
    return 0;
}`
  },
  {
    id: 10,
    name: "Palindrome Number",
    level: "Beginner",
    description: "Check whether a number is a palindrome.",
    code: `#include <stdio.h>

int main() {
    int n, original, digit, reverse = 0;
    printf("Enter a number:\\n");
    scanf("%d", &n);
    original = n;

    while (n != 0) {
        digit = n % 10;
        reverse = reverse * 10 + digit;
        n = n / 10;
    }

    if (original == reverse)
        printf("Palindrome");
    else
        printf("Not Palindrome");

    return 0;
}`
  },
  {
    id: 11,
    name: "Array Sum and Average",
    level: "Intermediate",
    description: "Calculate the sum and average of array elements.",
    code: `#include <stdio.h>

int main() {
    int n, i, sum = 0;
    float average;

    printf("Enter the count:\\n");
    scanf("%d", &n);
    if (n < 1 || n > 20) {
        printf("Count must be 1 to 20");
        return 0;
    }
    int a[20];

    printf("Enter the numbers:\\n");
    for (i = 0; i < n; i++) {
        scanf("%d", &a[i]);
        sum += a[i];
    }

    average = (float)sum / n;

    printf("Sum = %d\\nAverage = %.2f", sum, average);
    return 0;
}`
  },
  {
    id: 12,
    name: "Largest Element in Array",
    level: "Intermediate",
    description: "Find the largest array element.",
    code: `#include <stdio.h>

int main() {
    int n, i, largest;

    printf("Enter the count:\\n");
    scanf("%d", &n);
    if (n < 1 || n > 20) {
        printf("Count must be 1 to 20");
        return 0;
    }
    int a[20];

    printf("Enter the numbers:\\n");
    for (i = 0; i < n; i++) {
        scanf("%d", &a[i]);
    }

    largest = a[0];

    for (i = 1; i < n; i++) {
        if (a[i] > largest) {
            largest = a[i];
        }
    }

    printf("Largest = %d", largest);
    return 0;
}`
  },
  {
    id: 13,
    name: "Linear Search",
    level: "Intermediate",
    description: "Search for an element in an array.",
    code: `#include <stdio.h>

int main() {
    int n, key, i, found = 0;

    printf("Enter the count:\\n");
    scanf("%d", &n);
    if (n < 1 || n > 20) {
        printf("Count must be 1 to 20");
        return 0;
    }
    int a[20];

    printf("Enter the numbers:\\n");
    for (i = 0; i < n; i++)
        scanf("%d", &a[i]);

    printf("Enter the number to search:\\n");
    scanf("%d", &key);

    for (i = 0; i < n; i++) {
        if (a[i] == key) {
            printf("Found at position %d", i + 1);
            found = 1;
            break;
        }
    }

    if (!found)
        printf("Not Found");

    return 0;
}`
  },
  {
    id: 14,
    name: "Binary Search",
    level: "Intermediate",
    description: "Search in a sorted array.",
    code: `#include <stdio.h>

int main() {
    int n, key, low = 0;
    int high, mid, i;

    printf("Enter the count:\\n");
    scanf("%d", &n);
    if (n < 1 || n > 20) {
        printf("Count must be 1 to 20");
        return 0;
    }
    int a[20];

    printf("Enter the sorted numbers:\\n");
    for (i = 0; i < n; i++)
        scanf("%d", &a[i]);

    printf("Enter the number to search:\\n");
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
}`
  },
  {
    id: 15,
    name: "Bubble Sort",
    level: "Intermediate",
    description: "Sort array elements using Bubble Sort.",
    code: `#include <stdio.h>

int main() {
    int n, i, j, temp;

    printf("Enter the count:\\n");
    scanf("%d", &n);
    if (n < 1 || n > 20) {
        printf("Count must be 1 to 20");
        return 0;
    }
    int a[20];

    printf("Enter the numbers:\\n");
    for (i = 0; i < n; i++)
        scanf("%d", &a[i]);

    for (i = 0; i < n - 1; i++) {
        for (j = 0; j < n - i - 1; j++) {
            if (a[j] > a[j + 1]) {
                temp = a[j];
                a[j] = a[j + 1];
                a[j + 1] = temp;
            }
        }
    }

    for (i = 0; i < n; i++)
        printf("%d ", a[i]);

    return 0;
}`
  },
  {
    id: 16,
    name: "Selection Sort",
    level: "Intermediate",
    description: "Sort array elements using Selection Sort.",
    code: `#include <stdio.h>

int main() {
    int n, i, j, min, temp;

    printf("Enter the count:\\n");
    scanf("%d", &n);
    if (n < 1 || n > 20) {
        printf("Count must be 1 to 20");
        return 0;
    }
    int a[20];

    printf("Enter the numbers:\\n");
    for (i = 0; i < n; i++)
        scanf("%d", &a[i]);

    for (i = 0; i < n - 1; i++) {
        min = i;

        for (j = i + 1; j < n; j++) {
            if (a[j] < a[min])
                min = j;
        }

        temp = a[i];
        a[i] = a[min];
        a[min] = temp;
    }

    for (i = 0; i < n; i++)
        printf("%d ", a[i]);

    return 0;
}`
  },
  {
    id: 17,
    name: "Matrix Addition",
    level: "Intermediate",
    description: "Add two matrices.",
    code: `#include <stdio.h>

int main() {
    int r, col, i, j;

    printf("Enter rows and columns:\\n");
    scanf("%d %d", &r, &col);
    if (r < 1 || r > 5 || col < 1 || col > 5) {
        printf("Sizes must be 1 to 5");
        return 0;
    }
    int a[r][col], b[r][col], c[r][col];

    printf("Enter the first matrix:\\n");
    for (i = 0; i < r; i++)
        for (j = 0; j < col; j++)
            scanf("%d", &a[i][j]);

    printf("Enter the second matrix:\\n");
    for (i = 0; i < r; i++)
        for (j = 0; j < col; j++)
            scanf("%d", &b[i][j]);

    for (i = 0; i < r; i++)
        for (j = 0; j < col; j++)
            c[i][j] = a[i][j] + b[i][j];

    for (i = 0; i < r; i++) {
        for (j = 0; j < col; j++)
            printf("%d ", c[i][j]);
        printf("\\n");
    }

    return 0;
}`
  },
  {
    id: 18,
    name: "Matrix Multiplication",
    level: "Intermediate",
    description: "Multiply two matrices.",
    code: `#include <stdio.h>

int main() {
    int r1, c1, r2, c2, i, j, k;

    printf("Enter rows and columns of the first matrix:\\n");
    scanf("%d %d", &r1, &c1);
    printf("Enter rows and columns of the second matrix:\\n");
    scanf("%d %d", &r2, &c2);
    if (r1 < 1 || r1 > 5 || c1 < 1 || c1 > 5 || r2 < 1 || r2 > 5 || c2 < 1 || c2 > 5) {
        printf("Sizes must be 1 to 5");
        return 0;
    }

    if (c1 != r2) {
        printf("Multiplication not possible");
        return 0;
    }

    int a[r1][c1], b[r2][c2], c[r1][c2];
    for (i = 0; i < r1; i++)
        for (j = 0; j < c2; j++)
            c[i][j] = 0;

    printf("Enter the first matrix:\\n");
    for (i = 0; i < r1; i++)
        for (j = 0; j < c1; j++)
            scanf("%d", &a[i][j]);

    printf("Enter the second matrix:\\n");
    for (i = 0; i < r2; i++)
        for (j = 0; j < c2; j++)
            scanf("%d", &b[i][j]);

    for (i = 0; i < r1; i++)
        for (j = 0; j < c2; j++)
            for (k = 0; k < c1; k++)
                c[i][j] += a[i][k] * b[k][j];

    for (i = 0; i < r1; i++) {
        for (j = 0; j < c2; j++)
            printf("%d ", c[i][j]);
        printf("\\n");
    }

    return 0;
}`
  },
  {
    id: 19,
    name: "String Reversal",
    level: "Intermediate",
    description: "Reverse a given string.",
    code: `#include <stdio.h>
#include <string.h>

int main() {
    char str[100];
    int i;

    printf("Enter a string:\\n");
    fgets(str, sizeof(str), stdin);
    str[strcspn(str, "\\n")] = '\\0';

    for (i = strlen(str) - 1; i >= 0; i--)
        printf("%c", str[i]);

    return 0;
}`
  },
  {
    id: 20,
    name: "Factorial Using Recursion",
    level: "Intermediate",
    description: "Calculate factorial using recursion.",
    code: `#include <stdio.h>

int factorial(int n) {
    if (n <= 1)
        return 1;

    return n * factorial(n - 1);
}

int main() {
    int n;
    printf("Enter n:\\n");
    scanf("%d", &n);

    printf("%d", factorial(n));
    return 0;
}`
  },
  {
    id: 21,
    name: "Print 1 to N (Do-While)",
    level: "Beginner",
    description: "Input: n (1 or more)",
    code: `#include <stdio.h>

int main() {
    int n, i = 1;
    printf("Enter n:\\n");
    scanf("%d", &n);
    do {
        printf("%d ", i);
        i++;
    } while (i <= n);
    return 0;
}`
  },
  {
    id: 22,
    name: "Addition Using a Function",
    level: "Beginner",
    description: "Input: two numbers",
    code: `#include <stdio.h>

int add(int a, int b) {
    return a + b;
}

int main() {
    int x, y, sum;
    printf("Enter two numbers:\\n");
    scanf("%d %d", &x, &y);
    sum = add(x, y);
    printf("Sum = %d", sum);
    return 0;
}`
  },
  {
    id: 23,
    name: "Maximum of Two Using a Function",
    level: "Beginner",
    description: "Input: two numbers",
    code: `#include <stdio.h>

int maximum(int a, int b) {
    if (a > b)
        return a;
    return b;
}

int main() {
    int x, y, big;
    printf("Enter two numbers:\\n");
    scanf("%d %d", &x, &y);
    big = maximum(x, y);
    printf("Maximum = %d", big);
    return 0;
}`
  },
  {
    id: 24,
    name: "Sum of Squares Using Nested Function Calls",
    level: "Intermediate",
    description: "Input: two numbers",
    code: `#include <stdio.h>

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
    printf("Enter two numbers:\\n");
    scanf("%d %d", &x, &y);
    result = sum_of_squares(x, y);
    printf("Result = %d", result);
    return 0;
}`
  },
  {
    id: 25,
    name: "Global and Local Variables",
    level: "Intermediate",
    description: "Input: one number",
    code: `#include <stdio.h>
int total = 0;

void add(int value) {
    int count = 1;
    total = total + value;
    count = count + 1;
}

int main() {
    int n;
    printf("Enter a number:\\n");
    scanf("%d", &n);
    add(n);
    add(n);
    printf("Global total = %d", total);
    return 0;
}`
  },
  {
    id: 26,
    name: "String Length",
    level: "Beginner",
    description: "Input: one word (up to 19 letters)",
    code: `#include <stdio.h>

int main() {
    char str[50];
    int length = 0;
    printf("Enter a word:\\n");
    scanf("%49s", str);
    while (str[length] != '\\0')
        length++;
    printf("Length = %d", length);
    return 0;
}`
  },
  {
    id: 27,
    name: "String Copy and Compare",
    level: "Intermediate",
    description: "Input: two words (up to 19 letters each)",
    code: `#include <stdio.h>
#include <string.h>

int main() {
    char first[50], second[50], copy[50];
    int result;
    printf("Enter the first word:\\n");
    scanf("%49s", first);
    printf("Enter the second word:\\n");
    scanf("%49s", second);
    strcpy(copy, first);
    result = strcmp(copy, second);
    printf("Copy = %s\\n", copy);
    if (result == 0)
        printf("Same");
    else
        printf("Different");
    return 0;
}`
  },
  {
    id: 28,
    name: "Stack",
    level: "Intermediate",
    description: "Input: count (1 to 10), then the numbers",
    code: `#include <stdio.h>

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
    printf("Enter the count:\\n");
    scanf("%d", &n);
    if (n < 1 || n > 10)
        return 0;
    printf("Enter the numbers:\\n");
    for (i = 0; i < n; i++) {
        scanf("%d", &x);
        push(x);
    }
    while (top >= 0) {
        x = pop();
        printf("%d ", x);
    }
    return 0;
}`
  },
  {
    id: 29,
    name: "Queue",
    level: "Intermediate",
    description: "Input: count (1 to 10), then the numbers",
    code: `#include <stdio.h>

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
    printf("Enter the count:\\n");
    scanf("%d", &n);
    if (n < 1 || n > 10)
        return 0;
    printf("Enter the numbers:\\n");
    for (i = 0; i < n; i++) {
        scanf("%d", &x);
        enqueue(x);
    }
    while (front <= rear) {
        x = dequeue();
        printf("%d ", x);
    }
    return 0;
}`
  }
];

function ProgramsLibrary({ onBack, onSelectProgram }) {
  const [search, setSearch] = useState("");
  const [level, setLevel] = useState("All");

  const filteredPrograms = programs.filter((program) => {
    const matchesSearch = program.name
      .toLowerCase()
      .includes(search.toLowerCase());

    const matchesLevel =
      level === "All" || program.level === level;

    return matchesSearch && matchesLevel;
  });

  return (
    <div className="library-page">
      <button className="library-back" onClick={onBack}>
        ← Back
      </button>

      <h1>Explore C Programs</h1>
      <p className="library-subtitle">
        Choose a C program and learn how it executes step by step.
      </p>

      <div className="library-filters">
        <input
          type="text"
          placeholder="Search programs..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />

        <select
          value={level}
          onChange={(e) => setLevel(e.target.value)}
        >
          <option value="All">All Programs</option>
          <option value="Beginner">Beginner</option>
          <option value="Intermediate">Intermediate</option>
        </select>
      </div>

      <div className="program-grid">
        {filteredPrograms.map((program) => (
          <div className="program-card" key={program.id}>
            <span className={
              program.level === "Beginner"
                ? "level beginner"
                : "level intermediate"
            }>
              {program.level}
            </span>

            <h3>{program.name}</h3>
            <p>{program.description}</p>

            <button onClick={() => onSelectProgram(program)}>
              Select Program →
            </button>
          </div>
        ))}
      </div>

      {filteredPrograms.length === 0 && (
        <p className="no-programs">No programs found.</p>
      )}
    </div>
  );
}

export default ProgramsLibrary;

