import type { Config } from "tailwindcss";
const v = (n: string) => `var(--${n})`;
export default {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: { extend: {
    colors: { canvas: v("bg"), surf: v("surf"), ink: v("tx"), mute: v("tx2"), line: v("bd"), action: v("blue"), lnk: v("lnk"), accent: v("accent"),
      side: v("side"), side2: v("side2"), stx: v("stx"), smut: v("smut"), sbd: v("sbd"), sact: v("sact"), sacc: v("sacc"), sab: "var(--sab, var(--side2))",
      ok: v("ok"), okbg: v("okbg"), warn: v("warn"), warnbg: v("warnbg"), err: v("err"), errbg: v("errbg"), info: v("info"), infobg: v("infobg"), hub: v("hub"), hubtx: v("hubtx") },
    fontFamily: { sans: ["IBM Plex Sans", "system-ui", "-apple-system", "Segoe UI", "sans-serif"] },
    keyframes: { dash: { to: { strokeDashoffset: "-14" } } },
    borderRadius: { DEFAULT: "6px", lg: "10px", xl: "12px" },
  } },
  plugins: [],
} satisfies Config;
