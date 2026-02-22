import { useEffect } from "react";

export default function useDarkMode() {
  useEffect(() => {
    const key = "ai-trading-theme";
    const initial = localStorage.getItem(key) || "dark";
    if (initial === "dark") document.documentElement.classList.add("dark");

    const toggle = (event) => {
      if (event.key.toLowerCase() !== "d") return;
      document.documentElement.classList.toggle("dark");
      localStorage.setItem(key, document.documentElement.classList.contains("dark") ? "dark" : "light");
    };

    window.addEventListener("keydown", toggle);
    return () => window.removeEventListener("keydown", toggle);
  }, []);
}
