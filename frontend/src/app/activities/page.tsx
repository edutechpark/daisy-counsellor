"use client";
import { useEffect, useState } from "react";
import { api, ActivityOut } from "@/lib/api";

const TRACK_LABEL: Record<string, string> = {
  calm_now: "즉각 진정",
  cbt: "CBT",
  mindfulness: "마음챙김",
};

export default function ActivitiesPage() {
  const [items, setItems] = useState<ActivityOut[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<string>("");

  useEffect(() => {
    api.listActivities(filter || undefined).then(setItems).catch((e) => setError(e.message));
  }, [filter]);

  return (
    <>
      <h1>자가 자원 활동</h1>
      <p className="muted">짧은 시간 동안 할 수 있는 활동들. 하기 전과 후의 마음 상태를 0–10으로 기록하면 변화를 볼 수 있어요.</p>

      <div className="row" style={{ marginBottom: 16 }}>
        <button className={filter === "" ? "primary" : "ghost"} onClick={() => setFilter("")}>전체</button>
        <button className={filter === "calm_now" ? "primary" : "ghost"} onClick={() => setFilter("calm_now")}>즉각 진정</button>
        <button className={filter === "cbt" ? "primary" : "ghost"} onClick={() => setFilter("cbt")}>CBT</button>
        <button className={filter === "mindfulness" ? "primary" : "ghost"} onClick={() => setFilter("mindfulness")}>마음챙김</button>
      </div>

      {error && <div className="alert warn">{error}</div>}
      {!items ? <p>불러오는 중…</p> : (
        <div className="list-grid">
          {items.map((a) => (
            <div className="card" key={a.code}>
              <div className="muted" style={{ fontSize: "0.8rem" }}>{TRACK_LABEL[a.track] || a.track} · {Math.round(a.duration_sec / 60)}분</div>
              <h3 style={{ margin: "6px 0 8px" }}>{a.title}</h3>
              <p style={{ marginBottom: 12 }}>{a.description}</p>
              <details>
                <summary className="muted" style={{ cursor: "pointer" }}>단계 보기 ({a.steps.length}단계)</summary>
                <ol style={{ paddingLeft: 18, marginTop: 8 }}>
                  {a.steps.map((s, i) => (
                    <li key={i} style={{ marginBottom: 4 }}>
                      <span className="muted">[{s.seconds}초]</span> {s.text}
                    </li>
                  ))}
                </ol>
              </details>
            </div>
          ))}
        </div>
      )}
    </>
  );
}
