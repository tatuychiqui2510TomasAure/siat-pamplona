/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', "Inter", "system-ui", "sans-serif"],
      },
      colors: {
        forest: {
          950: "#0A1611",
          900: "#0F1F18",
          800: "#173025",
          700: "#1F4233",
          600: "#246B4C",
        },
      },
      boxShadow: {
        bento: "0 4px 24px -4px rgba(15, 31, 24, 0.06), 0 1px 3px rgba(15, 31, 24, 0.04)",
      },
    },
  },
  plugins: [],
};