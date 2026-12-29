import { useEffect, useState } from "react";

const code = `#include <stdio.h>

int main() {
    int a = 10;
    int b = 20;
    int sum = a + b;

    printf("%d", sum);

    return 0;
}`;
const lines = code.split("\n");
const runOrder = [2, 3, 4, 5, 7, 9]; // lines highlighted as if running

// Types the sample program, then highlights it line by line, and repeats
function TypingCode() {
  const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const [tick, setTick] = useState(0);
  const typing = code.length;
  const total = typing + (runOrder.length + 3) * 18;

  useEffect(() => {
    if (still) return;
    const timer = setInterval(() => setTick((t) => (t + 1) % total), 45);
    return () => clearInterval(timer);
  }, [still, total]);

  const shown = still ? typing : Math.min(tick, typing);
  const active = tick > typing ? runOrder[Math.floor((tick - typing) / 18)] : -1;
  let start = 0;

  return (
    <pre>
      {lines.map((text, i) => {
        const visible = text.slice(0, Math.max(0, shown - start));
        start += text.length + 1;
        return (
          <span key={i} className={i === active ? "cv-code-line cv-active" : "cv-code-line"}>
            {visible}
          </span>
        );
      })}
    </pre>
  );
}

export default TypingCode;
