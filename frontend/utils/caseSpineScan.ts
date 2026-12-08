// Game Shelf lab: what a case scan upload can be, checked in the browser before it's sent
// (the server checks the same: backend/app/services/copy_spine_service.py).

export const SPINE_SCAN_MIN_HEIGHT = 1000;
const WRAP_MIN_RATIO = 1.3;
const WRAP_MAX_RATIO = 2.1;
const SPINE_ONLY_MIN_RATIO = 6;
// The spine keeps at least this share of the scan's width, and at most this.
export const SPINE_MIN_GAP = 0.01;
export const SPINE_MAX_GAP = 0.3;
export const SPINE_SCAN_MAX_MB = 50;
export const SPINE_SCAN_ACCEPT = ".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp";

export type SpineScanKind = "wrap" | "spine";
export type SpineScanProblem = "unsupported" | "tooLarge" | "tooSmall" | "shape";

export function spineScanKind(width: number, height: number): SpineScanKind | null {
  if (height >= SPINE_ONLY_MIN_RATIO * width) return "spine";
  const ratio = width / height;
  return ratio >= WRAP_MIN_RATIO && ratio <= WRAP_MAX_RATIO ? "wrap" : null;
}

// The dialogs.caseSpine.errors.* key for a picked image the server would refuse, or null.
export function spineScanProblem(
  file: { type: string; size: number },
  size: { width: number; height: number } | null
): SpineScanProblem | null {
  if (!["image/jpeg", "image/png", "image/webp"].includes(file.type) || size == null) return "unsupported";
  if (file.size > SPINE_SCAN_MAX_MB * 1024 * 1024) return "tooLarge";
  if (size.height < SPINE_SCAN_MIN_HEIGHT) return "tooSmall";
  return spineScanKind(size.width, size.height) == null ? "shape" : null;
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
