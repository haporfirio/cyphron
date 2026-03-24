import type { DetectedTechnology } from "@/types";

interface TechnologyBadgesProps {
  technologies: DetectedTechnology[];
}

export function TechnologyBadges({ technologies }: TechnologyBadgesProps) {
  if (!technologies.length) return null;

  return (
    <div className="flex flex-wrap gap-1.5">
      {technologies.map((tech) => (
        <span
          key={tech.id}
          className="rounded-full bg-[#1a2844] px-2 py-0.5 text-xs text-[#6b7a8d]"
        >
          {tech.name}
          {tech.version ? ` ${tech.version}` : ""}
        </span>
      ))}
    </div>
  );
}
