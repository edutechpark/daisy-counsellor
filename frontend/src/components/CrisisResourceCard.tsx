import type { CrisisResource } from "@/lib/api";

export default function CrisisResourceCard({ resource }: { resource: CrisisResource }) {
  const isImmediate = resource.tier === "immediate";
  return (
    <div className={`card${isImmediate ? " crisis" : ""}`}>
      <h3 style={{ margin: "0 0 6px" }}>{resource.name}</h3>
      <div className="phone">
        <a href={`tel:${resource.phone.replace(/-/g, "")}`}>📞 {resource.phone}</a>
      </div>
      <p style={{ margin: "8px 0" }}>{resource.description}</p>
      <div className="muted">{resource.hours} · {resource.operator}</div>
      {resource.web_url && (
        <div style={{ marginTop: 8 }}>
          <a href={resource.web_url} target="_blank" rel="noreferrer">{resource.web_url}</a>
        </div>
      )}
    </div>
  );
}
