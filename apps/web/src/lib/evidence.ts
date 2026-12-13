import { create } from "zustand";

/** One hover/selection store shared by the field list and the document pane (TRD 14). */
interface EvidenceState {
  hovered: string | null;
  selected: string | null;
  setHovered: (k: string | null) => void;
  select: (k: string | null) => void;
}
export const useEvidenceSelection = create<EvidenceState>((set) => ({
  hovered: null, selected: null,
  setHovered: (hovered) => set({ hovered }),
  select: (selected) => set({ selected }),
}));
