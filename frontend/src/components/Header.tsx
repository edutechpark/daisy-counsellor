"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { clearToken, getStoredUser, getToken } from "@/lib/auth";

export default function Header() {
  const [user, setUser] = useState<{ email: string; role: string } | null>(null);

  useEffect(() => {
    if (getToken()) setUser(getStoredUser());
  }, []);

  return (
    <header className="app-header">
      <Link href="/" className="brand">counsellor</Link>
      <nav style={{ marginLeft: "auto" }}>
        <Link href="/chat">대화</Link>
        <Link href="/checkin">체크인</Link>
        <Link href="/activities">자가 자원</Link>
        <Link href="/resources">위기 자원</Link>
        {user?.role && user.role !== "student" && <Link href="/teacher">교사</Link>}
        {user ? (
          <a href="#" onClick={(e) => { e.preventDefault(); clearToken(); location.href = "/"; }}>로그아웃</a>
        ) : (
          <Link href="/login">로그인</Link>
        )}
      </nav>
    </header>
  );
}
