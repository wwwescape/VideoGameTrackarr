import type { CopyCondition } from "../api/types";

// One condition scale, best first, shared by game copies and owned consoles and accessories.
// Mirrors the backend's CopyCondition enum (backend/app/models/library.py). Poor is worn but
// working; Damaged is broken or for parts.
export const CONDITIONS: CopyCondition[] = [
  "sealed",
  "mint",
  "like_new",
  "very_good",
  "good",
  "fair",
  "poor",
  "damaged",
];

export const conditionLabelKey = (condition: CopyCondition): string => `common.condition.${condition}`;
