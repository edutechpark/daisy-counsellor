import Link from "next/link";

export default function Home() {
  return (
    <>
      <div className="ai-banner">
        저는 <strong>AI 상담 도우미</strong>예요. 사람 상담선생님이 아닙니다.
        위험한 상황에서는 즉시 학교 선생님과 외부 기관(109/1388)에 안전하게 연결돼요.
      </div>

      <h1 style={{ marginTop: 0 }}>안녕! 오늘 어땠어?</h1>
      <p>매일 짧은 감정 체크인으로 마음을 살펴봐요. 활동도 함께 해볼 수 있어요.</p>

      <div className="list-grid" style={{ marginTop: 24 }}>
        <Link href="/chat" className="card" style={{ display: "block" }}>
          <h3 style={{ marginTop: 0 }}>AI와 대화하기</h3>
          <p className="muted">편하게 얘기해줘. 위기 신호는 사람 선생님께 연결돼요.</p>
        </Link>
        <Link href="/checkin" className="card" style={{ display: "block" }}>
          <h3 style={{ marginTop: 0 }}>오늘의 체크인</h3>
          <p className="muted">6가지 감정을 슬라이더로. 30초면 끝나요.</p>
        </Link>
        <Link href="/activities" className="card" style={{ display: "block" }}>
          <h3 style={{ marginTop: 0 }}>자가 자원 활동</h3>
          <p className="muted">호흡·그라운딩·마음챙김. 1–15분 단위.</p>
        </Link>
        <Link href="/resources" className="card" style={{ display: "block" }}>
          <h3 style={{ marginTop: 0 }}>위기 자원</h3>
          <p className="muted">언제든 전화·채팅으로 도움받을 수 있어요.</p>
        </Link>
      </div>

      <div className="card" style={{ marginTop: 32 }}>
        <h3 style={{ marginTop: 0 }}>데이터 정책</h3>
        <ul className="muted" style={{ marginBottom: 0 }}>
          <li>너의 짧은 글은 24시간 후에 자동으로 가명화돼요.</li>
          <li>학교 전문상담선생님은 도움을 주기 위해 요약을 볼 수 있어요.</li>
          <li>위급 상황에서는 보호자에게 알릴 수 있어요.</li>
        </ul>
      </div>
    </>
  );
}
