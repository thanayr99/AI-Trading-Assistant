/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        brand: "#1d4ed8",
        brandSoft: "#dbeafe",
        brandMid: "#93c5fd",
        ink: "#0f172a",
        coral: "#ef4444",
      },
    },
  },
  plugins: [],
};
