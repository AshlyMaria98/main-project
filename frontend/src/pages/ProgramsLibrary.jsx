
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
    int a[100], n, i, sum = 0;
    float average;

    scanf("%d", &n);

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
    int a[100], n, i, largest;

    scanf("%d", &n);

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
    int a[100], n, key, i, found = 0;

    scanf("%d", &n);

    for (i = 0; i < n; i++)
        scanf("%d", &a[i]);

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
    int a[100], n, key, low = 0;
    int high, mid, i;

    scanf("%d", &n);

    for (i = 0; i < n; i++)
        scanf("%d", &a[i]);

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
    int a[100], n, i, j, temp;

    scanf("%d", &n);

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
    int a[100], n, i, j, min, temp;

    scanf("%d", &n);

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
    int a[10][10], b[10][10], c[10][10];
    int r, col, i, j;

    scanf("%d %d", &r, &col);

    for (i = 0; i < r; i++)
        for (j = 0; j < col; j++)
            scanf("%d", &a[i][j]);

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
    int a[10][10], b[10][10], c[10][10] = {0};
    int r1, c1, r2, c2, i, j, k;

    scanf("%d %d", &r1, &c1);
    scanf("%d %d", &r2, &c2);

    if (c1 != r2) {
        printf("Multiplication not possible");
        return 0;
    }

    for (i = 0; i < r1; i++)
        for (j = 0; j < c1; j++)
            scanf("%d", &a[i][j]);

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
    scanf("%d", &n);

    printf("%d", factorial(n));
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

