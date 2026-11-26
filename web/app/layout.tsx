import type { Metadata } from "next";
import { MotionProvider } from "@/components/MotionPrimitives";
import "./globals.css";

export const metadata: Metadata = {
  title: "Where Heat Meets Women's Work",
  description: "A state-level heat exposure and women’s work research atlas for India",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{ __html: `(function(){try{var t=localStorage.getItem('heat-theme');if(t!=='light'&&t!=='dark')t=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';document.documentElement.dataset.theme=t}catch(e){}})()` }} /></head>
      <body>
        <MotionProvider>{children}</MotionProvider>
      </body>
    </html>
  );
}
