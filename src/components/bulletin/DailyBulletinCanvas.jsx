import React, { useMemo } from "react";
import {
  renderBulletinSvg,
  CANVAS_WIDTH,
  CANVAS_HEIGHT,
} from "@/../base44/shared/bulletinSvg";

// The single canonical bulletin template component. It always renders at a
// fixed 1080x1350 and never adapts to its container — callers that need a
// smaller footprint (the admin preview, the full-preview modal) must scale
// this component from the outside with CSS `transform: scale()`, never by
// resizing it. This is also the exact component the PNG exporter rasterizes,
// so preview and export can never drift apart.
export default function DailyBulletinCanvas({ data, previewMode = true, debug = false }) {
  const isDebug = debug && process.env.NODE_ENV === "development";

  const result = useMemo(
    () => renderBulletinSvg(data, { previewMode, debug: isDebug }),
    [data, previewMode, isDebug]
  );

  if (result.blocked) {
    return (
      <div
        style={{ width: CANVAS_WIDTH, height: CANVAS_HEIGHT }}
        className="flex items-center justify-center bg-se-navy text-center p-10"
        dir="rtl"
      >
        <div className="max-w-md space-y-3 text-white">
          <p className="text-lg font-bold text-red-400">تعذّر إنشاء النشرة</p>
          <ul className="text-sm text-white/80 space-y-1">
            {result.errors.map((err) => (
              <li key={err}>{err}</li>
            ))}
          </ul>
        </div>
      </div>
    );
  }

  return (
    <div
      style={{ width: CANVAS_WIDTH, height: CANVAS_HEIGHT, flex: "0 0 auto" }}
      className="relative overflow-hidden bg-se-navy"
      dir="rtl"
      data-bulletin-canvas="true"
    >
      <div
        className="absolute inset-0 [&>svg]:block [&>svg]:h-full [&>svg]:w-full"
        dangerouslySetInnerHTML={{ __html: result.svg }}
      />
    </div>
  );
}

export { CANVAS_WIDTH, CANVAS_HEIGHT };
