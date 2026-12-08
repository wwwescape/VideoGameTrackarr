// A physical copy's cover: what an upload can be, checked in the browser before it's sent
// (the server checks the same: backend/app/services/copy_spine_service.py).

export const COVER_MIN_HEIGHT = 1000;
// Width / height of a full cover (back, spine and front laid flat) and of a front cover alone.
const FULL_MIN_RATIO = 1.3;
const FULL_MAX_RATIO = 2.1;
const FRONT_MIN_RATIO = 0.5;
const FRONT_MAX_RATIO = 1.1;
// The spine keeps at least this share of the cover's width, and at most this.
export const SPINE_MIN_GAP = 0.01;
export const SPINE_MAX_GAP = 0.3;
export const COVER_MAX_MB = 50;
export const COVER_ACCEPT = ".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp";

export type CoverKind = "full" | "front";
export type CoverProblem = "unsupported" | "tooLarge" | "tooSmall" | "shape";

export function coverKind(width: number, height: number): CoverKind | null {
  const ratio = width / height;
  if (ratio >= FULL_MIN_RATIO && ratio <= FULL_MAX_RATIO) return "full";
  return ratio >= FRONT_MIN_RATIO && ratio <= FRONT_MAX_RATIO ? "front" : null;
}

// The dialogs.copyCover.errors.* key for a picked image the server would refuse, or null.
export function coverProblem(
  file: { type: string; size: number },
  size: { width: number; height: number } | null
): CoverProblem | null {
  if (!["image/jpeg", "image/png", "image/webp"].includes(file.type) || size == null) return "unsupported";
  if (file.size > COVER_MAX_MB * 1024 * 1024) return "tooLarge";
  if (size.height < COVER_MIN_HEIGHT) return "tooSmall";
  return coverKind(size.width, size.height) == null ? "shape" : null;
}

// The image's pixel size, or null when the browser can't read it.
export function readImageSize(file: Blob): Promise<{ width: number; height: number } | null> {
  return new Promise((resolve) => {
    const url = URL.createObjectURL(file);
    const image = new Image();
    image.onload = () => {
      URL.revokeObjectURL(url);
      resolve({ width: image.naturalWidth, height: image.naturalHeight });
    };
    image.onerror = () => {
      URL.revokeObjectURL(url);
      resolve(null);
    };
    image.src = url;
  });
}
