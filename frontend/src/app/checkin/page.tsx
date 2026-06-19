"use client";
import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, CheckInSubmitResponse, CrisisResource } from "@/lib/api";
import { getStoredUser, getToken } from "@/lib/auth";
import MoodSliders, { initialMood, MoodValues } from "@/components/MoodSliders";
import CrisisResourceCard from "@/components/CrisisResourceCard";

export default function CheckInPage() {
  const router = useRouter();
  const [mood, setMood] = useState<MoodValues>(initialMood);
  const [freeText, setFreeText] = useState("");
  const [result, setResult] = useState<CheckInSubmitResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [studentId, setStudentId] = useState<string | null>(null);

  useEffect(() => {
    const tok = getToken();
    if (!tok) {
      router.push("/login");
      return;
    }
    const u = getStoredUser<{ student_id_hashed: string | null; role: string }>();
    if (u?.student_id_hashed) setStudentId(u.student_id_hashed);
  }, [router]);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!studentId) {
      setError("학생 식별자가 없어요. 로그인 다시 해주세요.");
      return;
    }
    setError(null);
    setLoading(true);
    try {
      const r = await api.submitCheckin({
        student_id_hashed: studentId,
        ...mood,
        free_text: freeText.trim() || undefined,
      });
      setResult(r);
    } catch (e: any) {
      setError(e.message || "제출 중 오류가 발생했어요.");
    } finally {
      setLoading(false);
    }
  }

  if (result) return <ResultView result={result} onAgain={() => { setResult(null); setMood(initialMood); setFreeText(""); }} />;

  return (
    <>
      <div className="ai-banner">저는 AI 상담 도우미예요. 위기 상황은 학교 선생님께 연결돼요.</div>
      <h1>오늘의 체크인</h1>
      <p className="muted">지금 마음 상태를 슬라이더로 표시해주세요.</p>

      <form onSubmit={onSubmit} className="card">
        <MoodSliders value={mood} onChange={setMood} />

        <div className="field" style={{ marginTop: 18 }}>
          <label>오늘 있었던 일을 짧게 적어줘도 좋아요 (선택, 최대 500자)</label>
          <textarea
            rows={3}
            maxLength={500}
            value={freeText}
            onChange={(e) => setFreeText(e.target.value)}
            placeholder="예: 시험을 망쳐서 속상해…"
          />
        </div>

        {error && <div className="alert warn">{error}</div>}

        <button type="submit" className="primary" disabled={loading}>
          {loading ? "보내는 중..." : "체크인 보내기"}
        </button>
      </form>
    </>
  );
}

function ResultView({ result, onAgain }: { result: CheckInSubmitResponse; onAgain: () => void }) {
  const tier = result.decision?.tier;
  const isCrisis = tier === "T3_live_teacher_session" || tier === "T4_external_referral";
  const isConcern = tier === "T2_async_teacher_msg";

  return (
    <>
      <h1>체크인 완료</h1>
      {isCrisis && (
        <div className="alert crisis">
          <strong>네가 안전한 것이 가장 중요해.</strong>
          <p>지금 너의 마음을 잘 들어주실 분이 필요해 보여. 바로 도움받을 수 있어.</p>
        </div>
      )}
      {isConcern && (
        <div className="alert warn">
          <strong>요즘 많이 힘들었구나.</strong>
          <p>학교 전문상담선생님께 비밀이 보장된 채로 이야기해볼 수 있어.</p>
        </div>
      )}
      {!isCrisis && !isConcern && (
        <div className="alert success">잘 기록했어요. 내일도 만나요!</div>
      )}

      {result.decision?.resources?.length ? (
        <>
          <h2 style={{ marginTop: 28 }}>도움받을 수 있는 곳</h2>
          <div className="list-grid">
            {result.decision.resources.map((r: CrisisResource) => (
              <CrisisResourceCard key={r.code} resource={r} />
            ))}
          </div>
        </>
      ) : null}

      <div className="row" style={{ marginTop: 24 }}>
        <button className="ghost" onClick={onAgain}>다시 체크인</button>
        <a href="/activities" className="button primary">자가 자원 활동 해보기</a>
      </div>
    </>
  );
}
