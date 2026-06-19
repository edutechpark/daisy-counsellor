"use client";
import { useEffect, useState } from "react";
import { api, CrisisResource } from "@/lib/api";
import CrisisResourceCard from "@/components/CrisisResourceCard";

export default function ResourcesPage() {
  const [items, setItems] = useState<CrisisResource[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.listResources().then(setItems).catch((e) => setError(e.message));
  }, []);

  return (
    <>
      <h1>위기 자원</h1>
      <p className="muted">24시간 이용 가능한 무료·익명 자원들이에요. 누구든 전화할 수 있어요.</p>

      {error && <div className="alert warn">{error}</div>}
      {!items ? <p>불러오는 중…</p> : (
        <div className="list-grid">
          {items.map((r) => <CrisisResourceCard key={r.code} resource={r} />)}
        </div>
      )}

      <div className="card" style={{ marginTop: 24 }}>
        <h3 style={{ marginTop: 0 }}>안전 계획 만들기</h3>
        <p>위기 신호가 올 때 어떻게 할지 미리 계획을 세워두면 도움이 돼요. Stanley-Brown 6단계 안전 계획을 학교 전문상담선생님과 함께 작성할 수 있어요.</p>
      </div>
    </>
  );
}
