"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, AuditEventOut } from "@/lib/api";
import { getStoredUser, getToken } from "@/lib/auth";

interface CasePayload {
  case_id: number;
  tier: string;
  level: string;
  source?: string;
  chronic_stress?: boolean;
}

export default function TeacherPage() {
  const router = useRouter();
  const [events, setEvents] = useState<AuditEventOut[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!getToken()) { router.push("/login"); return; }
    const u = getStoredUser<{ role: string }>();
    if (u?.role === "student") { router.push("/"); return; }
    api.recentEscalations().then(setEvents).catch((e) => setError(e.message));
  }, [router]);

  function parsePayload(raw: string): CasePayload | null {
    try { return JSON.parse(raw) as CasePayload; } catch { return null; }
  }

  return (
    <>
      <h1>전문상담교사 케이스 큐</h1>
      <p className="muted">최근 발생한 escalation 이벤트. tier가 높을수록 신속 대응이 필요합니다.</p>

      {error && <div className="alert warn">{error}</div>}
      {!events ? <p>불러오는 중…</p> : events.length === 0 ? (
        <div className="card">현재 대기 중인 케이스가 없습니다.</div>
      ) : (
        <div className="list-grid">
          {events.map((e) => {
            const p = parsePayload(e.payload_json);
            const isImminent = p?.tier === "T4_external_referral";
            const isCrisis = p?.tier === "T3_live_teacher_session";
            return (
              <div className={`card${isImminent ? " crisis" : ""}`} key={e.id}>
                <div className="row" style={{ justifyContent: "space-between" }}>
                  <strong>Case #{p?.case_id ?? "—"}</strong>
                  <span className={isImminent ? "phone" : "muted"} style={{ fontSize: "0.85rem" }}>
                    {p?.tier ?? "?"}
                  </span>
                </div>
                <div className="muted" style={{ fontSize: "0.85rem", margin: "6px 0" }}>{e.timestamp}</div>
                <div>학생: <code>{e.subject_ref}</code></div>
                <div>위험 등급: <strong style={{ color: isImminent || isCrisis ? "var(--crisis)" : "inherit" }}>{p?.level}</strong></div>
                {p?.chronic_stress && <div className="alert warn" style={{ marginTop: 8 }}>7일 연속 스트레스 임계 초과</div>}
                {p?.source && <div className="muted" style={{ fontSize: "0.85rem" }}>source: {p.source}</div>}
              </div>
            );
          })}
        </div>
      )}
    </>
  );
}
