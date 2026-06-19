"use client";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { setStoredUser, setToken } from "@/lib/auth";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const tr = await api.login(email, password);
      setToken(tr.access_token);
      setStoredUser(tr.user);
      router.push(tr.user.role === "student" ? "/checkin" : "/teacher");
    } catch (e: any) {
      setError("이메일 또는 비밀번호가 올바르지 않아요.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <h1>로그인</h1>
      <p className="muted">학교에서 발급받은 계정으로 로그인해주세요.</p>
      <form onSubmit={onSubmit} className="card" style={{ maxWidth: 420 }}>
        <div className="field">
          <label>이메일</label>
          <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <div className="field">
          <label>비밀번호</label>
          <input type="password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        </div>
        {error && <div className="alert warn">{error}</div>}
        <button type="submit" className="primary" disabled={loading}>
          {loading ? "로그인 중..." : "로그인"}
        </button>
      </form>
    </>
  );
}
