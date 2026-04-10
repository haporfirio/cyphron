/**
 * Static gradient mesh background.
 * Pure CSS radial gradients — no blur, no animation, no JS, zero performance cost.
 */

const BLOBS = [
  { color: "rgba(0, 102, 255, 0.10)", size: "60vmax", x: "15%", y: "8%" },
  { color: "rgba(0, 200, 83, 0.05)", size: "50vmax", x: "80%", y: "20%" },
  { color: "rgba(0, 80, 200, 0.08)", size: "65vmax", x: "55%", y: "50%" },
  { color: "rgba(0, 150, 136, 0.06)", size: "55vmax", x: "10%", y: "65%" },
  { color: "rgba(0, 102, 255, 0.05)", size: "45vmax", x: "50%", y: "88%" },
];

export function GradientMesh() {
  return (
    <div
      className="fixed inset-0 pointer-events-none z-[1] overflow-hidden"
      aria-hidden="true"
    >
      {BLOBS.map((blob, i) => (
        <div
          key={i}
          className="absolute rounded-full"
          style={{
            width: blob.size,
            height: blob.size,
            left: blob.x,
            top: blob.y,
            background: `radial-gradient(circle, ${blob.color} 0%, transparent 65%)`,
            transform: "translate(-50%, -50%)",
          }}
        />
      ))}
    </div>
  );
}
