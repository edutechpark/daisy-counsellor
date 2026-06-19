"use client";
import { useState } from "react";

export interface MoodValues {
  happiness: number; sadness: number; anger: number;
  stress: number; worry: number; academic_anxiety: number;
}

const DIMS: Array<{ key: keyof MoodValues; label: string; help?: string }> = [
  { key: "happiness", label: "행복", help: "오늘 즐거웠던 정도" },
  { key: "sadness", label: "슬픔" },
  { key: "anger", label: "분노" },
  { key: "stress", label: "스트레스" },
  { key: "worry", label: "걱정" },
  { key: "academic_anxiety", label: "학업 불안" },
];

export default function MoodSliders({
  value,
  onChange,
}: {
  value: MoodValues;
  onChange: (v: MoodValues) => void;
}) {
  return (
    <div>
      {DIMS.map((d) => (
        <div className="mood-row" key={d.key}>
          <label htmlFor={d.key}>
            {d.label}
            {d.help && <div className="muted" style={{ fontSize: "0.75rem" }}>{d.help}</div>}
          </label>
          <input
            id={d.key}
            type="range"
            min={0}
            max={10}
            step={1}
            value={value[d.key]}
            onChange={(e) =>
              onChange({ ...value, [d.key]: Number(e.target.value) })
            }
          />
          <span className="val">{value[d.key]}</span>
        </div>
      ))}
    </div>
  );
}

export const initialMood: MoodValues = {
  happiness: 5, sadness: 0, anger: 0, stress: 0, worry: 0, academic_anxiety: 0,
};
