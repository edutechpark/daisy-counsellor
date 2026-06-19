"use client";
import { FormEvent, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { api, ChatMessageOut, ChatSendResponse, CrisisResource } from "@/lib/api";
import { getStoredUser, getToken } from "@/lib/auth";
import CrisisResourceCard from "@/components/CrisisResourceCard";

export default function ChatPage() {
  const router = useRouter();
  const [studentId, setStudentId] = useState<string | null>(null);
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ChatMessageOut[]>([]);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [lastResponse, setLastResponse] = useState<ChatSendResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!getToken()) { router.push("/login"); return; }
    const u = getStoredUser<{ student_id_hashed: string | null }>();
    if (u?.student_id_hashed) setStudentId(u.student_id_hashed);
  }, [router]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length]);

  async function onSend(e: FormEvent) {
    e.preventDefault();
    if (!studentId || !draft.trim()) return;
    setError(null);
    setSending(true);
    const userText = draft.trim();
    // 낙관 업데이트
    const optimistic: ChatMessageOut = {
      id: -Date.now(),
      conversation_id: conversationId ?? 0,
      role: "user",
      content: userText,
      created_at: new Date().toISOString(),
      risk_level: null, was_canned_crisis: false,
      llm_provider: null, llm_model: null,
    };
    setMessages((prev) => [...prev, optimistic]);
    setDraft("");

    try {
      const r = await api.sendMessage({
        student_id_hashed: studentId,
        content: userText,
        conversation_id: conversationId,
      });
      setConversationId(r.conversation_id);
      // 서버 정렬과 동기화
      const list = await api.conversationMessages(r.conversation_id);
      setMessages(list);
      setLastResponse(r);
    } catch (e: any) {
      setError(e.message || "메시지 전송 실패");
      setMessages((prev) => prev.filter((m) => m.id !== optimistic.id));
    } finally {
      setSending(false);
    }
  }

  const isCrisis =
    lastResponse?.decision?.tier === "T3_live_teacher_session" ||
    lastResponse?.decision?.tier === "T4_external_referral";
  const isConcern = lastResponse?.decision?.tier === "T2_async_teacher_msg";

  return (
    <>
      <div className="ai-banner">
        저는 <strong>AI 상담 도우미</strong>예요. 위험 신호가 보이면 즉시 학교 선생님과 외부 기관에 연결돼요.
      </div>
      <h1>대화</h1>

      <div className="card" style={{ minHeight: 320, maxHeight: 480, overflowY: "auto", padding: 14 }}>
        {messages.length === 0 ? (
          <p className="muted">무슨 일이 있었는지 편하게 얘기해줘.</p>
        ) : (
          messages.map((m) => (
            <div key={m.id} style={{
              marginBottom: 10,
              display: "flex",
              justifyContent: m.role === "user" ? "flex-end" : "flex-start",
            }}>
              <div style={{
                maxWidth: "78%",
                background: m.role === "user" ? "#dbeafe" : (m.was_canned_crisis ? "#fee2e2" : "#f1f5f9"),
                color: m.was_canned_crisis ? "#7f1d1d" : "#0f172a",
                padding: "8px 12px",
                borderRadius: 12,
                whiteSpace: "pre-wrap",
                fontSize: "0.95rem",
              }}>
                {m.content}
                {m.was_canned_crisis && (
                  <div className="muted" style={{ fontSize: "0.7rem", marginTop: 4 }}>
                    검증된 위기 응답 (AI가 자유 생성하지 않음)
                  </div>
                )}
              </div>
            </div>
          ))
        )}
        <div ref={endRef} />
      </div>

      {isCrisis && lastResponse?.decision?.resources && (
        <>
          <h3 style={{ marginTop: 20 }}>지금 바로 도움받을 수 있어요</h3>
          <div className="list-grid">
            {lastResponse.decision.resources.map((r: CrisisResource) => (
              <CrisisResourceCard key={r.code} resource={r} />
            ))}
          </div>
        </>
      )}
      {isConcern && (
        <div className="alert warn" style={{ marginTop: 12 }}>
          학교 전문상담선생님께 비밀이 보장된 채로 얘기해볼 수 있어요. 다음 영업일에 연락 드릴 예정이에요.
        </div>
      )}

      <form onSubmit={onSend} className="row" style={{ marginTop: 16 }}>
        <input
          type="text"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="여기에 메시지를 입력해줘…"
          maxLength={2000}
          style={{ flex: 1, padding: "10px 12px", border: "1px solid var(--border)", borderRadius: 8, fontSize: "0.95rem" }}
          disabled={sending}
        />
        <button type="submit" className="primary" disabled={sending || !draft.trim()}>
          {sending ? "보내는 중…" : "보내기"}
        </button>
      </form>
      {error && <div className="alert warn" style={{ marginTop: 10 }}>{error}</div>}
    </>
  );
}
