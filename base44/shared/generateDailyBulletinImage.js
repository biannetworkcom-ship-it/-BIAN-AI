import { renderBulletinSvg, validateBulletinData, CANVAS_WIDTH, CANVAS_HEIGHT } from "./bulletinSvg";

// Rasterizes the exact same template used by DailyBulletinCanvas — never a
// screenshot of the admin page, and never the scaled-down preview element —
// to a 1080x1350 PNG. Throws BulletinExportError with a user-facing message
// list when the bulletin isn't ready to publish.
export class BulletinExportError extends Error {
  constructor(errors) {
    super(errors.join(" "));
    this.name = "BulletinExportError";
    this.errors = errors;
  }
}

async function waitForFonts() {
  if (typeof document === "undefined" || !document.fonts) return;
  await document.fonts.load("700 40px Cairo");
  await document.fonts.load("500 20px Cairo");
  await document.fonts.ready;
}

function loadImage(src) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error(`تعذّر تحميل الصورة: ${src}`));
    img.src = src;
  });
}

async function waitForImages(data) {
  const urls = [data?.logoUrl, ...(data?.products || []).map((p) => p.imageUrl)].filter(Boolean);
  await Promise.all(urls.map(loadImage));
}

export async function generateDailyBulletinImage(data, { status = data?.status } = {}) {
  if (status !== "approved") {
    throw new BulletinExportError([
      "لا يمكن التصدير النهائي أو النشر إلا عند حالة الاعتماد (Approved).",
    ]);
  }

  const validation = validateBulletinData(data);
  if (!validation.valid) {
    throw new BulletinExportError(validation.errors);
  }

  await waitForFonts();
  await waitForImages(data);

  const result = renderBulletinSvg({ ...data, status }, { previewMode: false, debug: false });
  if (result.blocked) {
    throw new BulletinExportError(result.errors);
  }

  const svgBlob = new Blob([result.svg], { type: "image/svg+xml;charset=utf-8" });
  const svgUrl = URL.createObjectURL(svgBlob);

  try {
    const image = await loadImage(svgUrl);

    const canvas = document.createElement("canvas");
    canvas.width = CANVAS_WIDTH;
    canvas.height = CANVAS_HEIGHT;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(image, 0, 0, CANVAS_WIDTH, CANVAS_HEIGHT);

    const pngBlob = await new Promise((resolve) => canvas.toBlob(resolve, "image/png", 1));
    return { blob: pngBlob, width: CANVAS_WIDTH, height: CANVAS_HEIGHT };
  } finally {
    URL.revokeObjectURL(svgUrl);
  }
}
