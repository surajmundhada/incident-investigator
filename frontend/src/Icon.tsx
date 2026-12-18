import type { CSSProperties } from "react";
import {
  LayoutGrid,
  Activity,
  ArrowRight,
  ChevronRight,
  Search,
  Layers,
  Sparkles,
  Check,
  Clock,
  ShieldCheck,
  FileText,
  Plus,
} from "lucide-react";
const icons = {
  grid: LayoutGrid,
  pulse: Activity,
  arrow: ArrowRight,
  chevron: ChevronRight,
  search: Search,
  layers: Layers,
  spark: Sparkles,
  check: Check,
  clock: Clock,
  shield: ShieldCheck,
  document: FileText,
  plus: Plus,
};
export type IconName = keyof typeof icons;
export function Icon({
  name,
  size = 16,
  style,
}: {
  name: IconName;
  size?: number;
  style?: CSSProperties;
}) {
  const Component = icons[name];
  return (
    <Component
      size={size}
      style={style}
      strokeWidth={1.75}
      aria-hidden="true"
    />
  );
}
