/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        display: ['"Cabinet Grotesk"', "sans-serif"],
        sans: ['"Satoshi"', "sans-serif"],
      },
      colors: {
        brand: {
          yellow: "#ffe17c",
          charcoal: "#171e19",
          sage: "#b7c6c2",
          star: "#ffbc2e",
        },
      },
    },
  },
  plugins: [],
};
