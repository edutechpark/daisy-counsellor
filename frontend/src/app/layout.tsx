import "@/styles/globals.css";
import type { Metadata } from "next";
import Header from "@/components/Header";
import CrisisFooter from "@/components/CrisisFooter";

export const metadata: Metadata = {
  title: "counsellor — AI 정서지원 상담교사",
  description: "초중고 학생을 위한 AI 정서지원. 위험 신호는 즉시 사람 상담으로 연결합니다.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ko">
      <body>
        <Header />
        <main>{children}</main>
        <CrisisFooter />
      </body>
    </html>
  );
}
