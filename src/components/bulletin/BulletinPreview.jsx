import React, { useLayoutEffect, useRef, useState } from "react";
import DailyBulletinCanvas, { CANVAS_WIDTH, CANVAS_HEIGHT } from "@/components/bulletin/DailyBulletinCanvas";

// Small in-page preview used inside the template admin panel. It never
// resizes the template itself — it renders the real fixed-size
// DailyBulletinCanvas and scales it down visually with a CSS transform so
// what the admin sees is pixel-identical (just smaller) to the exported PNG.
export default function BulletinPreview({ data, className = "" }) {
  const containerRef = useRef(null);
  const [scale, setScale] = useState(0.3);

  useLayoutEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const update = () => {
      const width = el.clientWidth;
      if (width > 0) setScale(width / CANVAS_WIDTH);
    };
    update();
    const observer = new ResizeObserver(update);
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  return (
    <div
      ref={containerRef}
      className={`relative w-full overflow-hidden bg-se-navy ${className}`}
      style={{ height: CANVAS_HEIGHT * scale }}
    >
      <div style={{ transform: `scale(${scale})`, transformOrigin: "top center" }}>
        <DailyBulletinCanvas data={data} previewMode />
      </div>
    </div>
  );
}
