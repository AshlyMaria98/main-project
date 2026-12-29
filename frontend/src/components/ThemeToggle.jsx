import { useEffect, useState } from "react";
import "./theme.css";

function savedTheme() {
  try {
    return localStorage.getItem("cv-theme") || "dark";
  } catch {
    return "dark";
  }
}

function ThemeToggle() {
  const [theme, setTheme] = useState(savedTheme);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("cv-theme", theme);
    } catch {
      // the choice is just not remembered
    }
  }, [theme]);

  return (
    <button className="cv-theme" onClick={() => setTheme(theme === "dark" ? "light" : "dark")}>
      {theme === "dark" ? "☀ Light" : "☾ Dark"}
    </button>
  );
}

export default ThemeToggle;
