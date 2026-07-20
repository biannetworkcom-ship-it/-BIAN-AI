import React, { useState } from "react";
import { Minus, Plus, X } from "lucide-react";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import DailyBulletinCanvas, { CANVAS_WIDTH, CANVAS_HEIGHT } from "@/components/bulletin/DailyBulletinCanvas";

// "معاينة بالحجم الكامل" — renders the exact same DailyBulletinCanvas used
// for export, scaled with a CSS transform (never by resizing the canvas
// itself), inside a scrollable viewport so it never gets clipped on smaller
// screens.
export default function BulletinPreviewModal({ open, onOpenChange, data, warnings = [] }) {
  const [zoom, setZoom] = useState(0.65);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-5xl h-[94vh] p-4 overflow-auto bg-slate-100">
        <DialogTitle className="sr-only">معاينة بالحجم الكامل</DialogTitle>
        <div className="sticky top-0 z-10 flex items-center justify-between bg-white border rounded-xl p-2 mb-3">
          <div className="text-sm font-medium">1080 × 1350 بكسل — نسبة 4:5</div>
          <div className="flex gap-2">
            <Button size="icon" variant="outline" onClick={() => setZoom((z) => Math.max(0.35, z - 0.1))}>
              <Minus />
            </Button>
            <span className="w-14 text-center self-center">{Math.round(zoom * 100)}%</span>
            <Button size="icon" variant="outline" onClick={() => setZoom((z) => Math.min(1, z + 0.1))}>
              <Plus />
            </Button>
            <Button size="icon" variant="outline" onClick={() => onOpenChange(false)}>
              <X />
            </Button>
          </div>
        </div>

        {warnings.length > 0 && (
          <div className="mb-3 rounded-lg bg-amber-50 border border-amber-300 p-3 text-sm text-amber-900">
            تحذير منطقة الأمان/المحتوى: {warnings.join(" • ")}
          </div>
        )}

        <div
          className="mx-auto overflow-hidden"
          style={{ width: CANVAS_WIDTH * zoom, height: CANVAS_HEIGHT * zoom }}
        >
          <div style={{ transform: `scale(${zoom})`, transformOrigin: "top center" }}>
            <DailyBulletinCanvas data={data} previewMode debug />
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}
