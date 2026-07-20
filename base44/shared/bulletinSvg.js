// Single source of truth for the daily price bulletin template.
// Produces a fixed 1080x1350 SVG string consumed identically by the
// admin preview, the full-size preview modal, and the PNG exporter.

export const CANVAS_WIDTH = 1080;
export const CANVAS_HEIGHT = 1350;
export const CONTENT_PADDING_X = 56;
export const CONTENT_WIDTH = CANVAS_WIDTH - CONTENT_PADDING_X * 2; // 968
export const CONTENT_LEFT = CONTENT_PADDING_X;
export const CONTENT_RIGHT = CANVAS_WIDTH - CONTENT_PADDING_X;

export const FONT_FAMILY = "Cairo, 'Segoe UI', Tahoma, sans-serif";

export const REQUIRED_PRODUCTS = [
  { id: "gum_arabic", name: "الصمغ العربي" },
  { id: "sesame", name: "السمسم" },
  { id: "peanut", name: "الفول السوداني" },
  { id: "karkade", name: "الكركدي" },
  { id: "cotton", name: "القطن" },
];

export const DEFAULT_DISCLAIMER =
  "الأسعار استرشادية وقد تختلف وفق الجودة والكمية ومكان التسليم وظروف السوق.";
export const DEFAULT_TAGLINE = "معلومات السوق والمشترين في مكان واحد";
export const DEFAULT_PLATFORM_NAME = "Sudan Export";

const STATUS_RIBBON = {
  draft: "الأسعار قيد المراجعة — غير صالحة للنشر",
  review_required: "الأسعار قيد المراجعة — غير صالحة للنشر",
  demo: "بيانات تجريبية — غير صالحة للنشر",
  incomplete: "بيانات ناقصة — غير صالحة للنشر",
  approved: null,
};

const COLORS = {
  navyTop: "#0B2A4A",
  navyBottom: "#071A30",
  gold: "#C9A227",
  goldLight: "#E4C766",
  white: "#FFFFFF",
  textMuted: "rgba(255,255,255,0.72)",
  hairline: "rgba(255,255,255,0.14)",
  up: "#22C55E",
  down: "#EF4444",
  flat: "#9CA3AF",
  cardBg: "#FFFFFF",
  cardBorder: "rgba(201,162,39,0.55)",
  cardText: "#0B2A4A",
  ribbonBg: "rgba(220,38,38,0.16)",
  ribbonBorder: "#DC2626",
  ribbonText: "#FCA5A5",
};

// ---------------------------------------------------------------- helpers --

function escapeXml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&apos;",
  }[c]));
}

function formatMoney(n) {
  if (!Number.isFinite(n)) return null;
  return n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function formatChange(pct) {
  if (!Number.isFinite(pct)) return null;
  const rounded = Math.round(pct * 10) / 10;
  const sign = rounded > 0 ? "+" : rounded < 0 ? "" : "";
  return `${sign}${rounded.toFixed(1)}%`;
}

function trendOf(pct) {
  if (!Number.isFinite(pct) || pct === 0) return "flat";
  return pct > 0 ? "up" : "down";
}

let measureCtx;
function getMeasureCtx() {
  if (typeof document === "undefined") return null;
  if (!measureCtx) {
    const canvas = document.createElement("canvas");
    measureCtx = canvas.getContext("2d");
  }
  return measureCtx;
}

function measureWidth(text, fontSize, weight = 400) {
  const ctx = getMeasureCtx();
  if (!ctx) return text.length * fontSize * 0.56; // heuristic fallback (SSR)
  ctx.font = `${weight} ${fontSize}px ${FONT_FAMILY}`;
  return ctx.measureText(text).width;
}

// Shrinks fontSize (never below `min`) until `text` fits inside `maxWidth`.
function fitFontSize(text, { max, min, weight = 700, maxWidth }) {
  let size = max;
  while (size > min && measureWidth(text, size, weight) > maxWidth) size -= 1;
  return size;
}

// ------------------------------------------------------------ validation --

export function validateBulletinData(data) {
  const errors = [];
  const incompleteProductIds = [];

  const missingLogo = !data?.logoUrl;
  if (missingLogo) errors.push("لا يمكن إنشاء النشرة: الشعار الرسمي غير موجود.");

  const products = Array.isArray(data?.products) ? data.products : [];
  for (const required of REQUIRED_PRODUCTS) {
    const product = products.find((p) => p.id === required.id);
    const hasApprovedPrice =
      product?.types?.some(
        (t) => t.approved && Number.isFinite(t.priceMin) && Number.isFinite(t.priceMax)
      ) ?? false;
    if (!hasApprovedPrice) {
      incompleteProductIds.push(required.id);
      errors.push(`لا يمكن إنشاء النشرة: سعر ${required.name} غير متوفر أو غير معتمد.`);
    }
  }

  return { valid: errors.length === 0, errors, incompleteProductIds, missingLogo };
}

// ---------------------------------------------------------------- market summary --

function computeMarketSummary(products) {
  const rows = [];
  for (const product of products || []) {
    for (const type of product.types || []) {
      if (type.approved && Number.isFinite(type.changePercent)) {
        rows.push({ productName: product.name, typeName: type.name, changePercent: type.changePercent });
      }
    }
  }
  if (rows.length < 2) return null;

  const up = rows.filter((r) => r.changePercent > 0).length;
  const down = rows.filter((r) => r.changePercent < 0).length;
  const flat = rows.length - up - down;
  const allFlat = up === 0 && down === 0;

  const topGainer = rows.reduce((a, b) => (b.changePercent > (a?.changePercent ?? -Infinity) ? b : a), null);
  const topLoser = rows.reduce((a, b) => (b.changePercent < (a?.changePercent ?? Infinity) ? b : a), null);

  return {
    up,
    down,
    flat,
    allFlat,
    topGainer: !allFlat && topGainer?.changePercent > 0 ? topGainer : null,
    topLoser: !allFlat && topLoser?.changePercent < 0 ? topLoser : null,
  };
}

// ------------------------------------------------------------------- rows --

function buildRows(products) {
  const rows = [];
  for (const product of products || []) {
    const types = product.types?.length
      ? product.types
      : [{ id: `${product.id}_pending`, name: "—", priceMin: null, priceMax: null, changePercent: null, approved: false }];
    types.forEach((type, idx) => {
      rows.push({ product, type, isFirstOfProduct: idx === 0, rowSpan: types.length });
    });
  }
  return rows;
}

// --------------------------------------------------------------- layout --

function computeLayout({ totalRows, rowHeight, hasSummary, hasStatusRibbon }) {
  const headerH = 150;
  const dividerY = headerH;
  const alertTop = headerH + 12;
  const alertH = hasStatusRibbon ? 42 : 0;
  const tableHeaderH = 68;
  const tableBodyH = totalRows * rowHeight;
  const tableTop = alertTop + alertH + 16;
  const tableBottom = tableTop + tableHeaderH + tableBodyH;
  const summaryH = hasSummary ? 105 : 0;

  let gapAfterTable = 24;
  let gapAfterSummary = hasSummary ? 24 : 0;
  const disclaimerH = 80;
  const footerH = 130;
  const contentBottom = CANVAS_HEIGHT - footerH; // 1220

  let summaryTop = hasSummary ? tableBottom + gapAfterTable : null;
  let disclaimerTop = hasSummary ? summaryTop + summaryH + gapAfterSummary : tableBottom + gapAfterTable;
  let flexGap = contentBottom - (disclaimerTop + disclaimerH);

  // Keep the gap right before the footer from ballooning into one big
  // empty area: push the excess back into the gaps around the table/summary.
  if (flexGap > 100) {
    const extra = Math.min(flexGap - 100, 160);
    gapAfterTable += hasSummary ? extra / 2 : extra;
    if (hasSummary) gapAfterSummary += extra / 2;
    summaryTop = hasSummary ? tableBottom + gapAfterTable : null;
    disclaimerTop = hasSummary ? summaryTop + summaryH + gapAfterSummary : tableBottom + gapAfterTable;
    flexGap = contentBottom - (disclaimerTop + disclaimerH);
  }

  return {
    headerH,
    dividerY,
    alertTop,
    alertH,
    tableTop,
    tableHeaderH,
    tableBottom,
    summaryTop,
    summaryH,
    disclaimerTop,
    disclaimerH,
    footerTop: CANVAS_HEIGHT - footerH,
    footerH,
    flexGap: Math.max(flexGap, 16),
  };
}

// Table columns, right-to-left (RTL): المنتج, النوع, السعر, التغير, الاتجاه
const COL_PRODUCT_W = 260;
const COL_TYPE_W = 150;
const COL_PRICE_W = 250;
const COL_CHANGE_W = 170;
const COL_TREND_W = 138;
// widths sum to CONTENT_WIDTH (968)

const COL_TREND_X = CONTENT_LEFT; // 56 -> 194
const COL_CHANGE_X = COL_TREND_X + COL_TREND_W; // 194 -> 364
const COL_PRICE_X = COL_CHANGE_X + COL_CHANGE_W; // 364 -> 614
const COL_TYPE_X = COL_PRICE_X + COL_PRICE_W; // 614 -> 764
const COL_PRODUCT_X = COL_TYPE_X + COL_TYPE_W; // 764 -> 1024

// ---------------------------------------------------------------- render --

export function renderBulletinSvg(data, options = {}) {
  const { previewMode = false, debug = false } = options;
  const elements = []; // for overflow checking: {name, left, top, right, bottom}
  const parts = [];

  const validation = validateBulletinData(data);
  const blockedByData = !previewMode && !validation.valid;
  if (blockedByData) {
    return {
      svg: "",
      blocked: true,
      errors: validation.errors,
      overflows: [],
      width: CANVAS_WIDTH,
      height: CANVAS_HEIGHT,
    };
  }

  const products = Array.isArray(data?.products) ? data.products : [];
  const showImages = data?.showImages !== false;
  const showSummary = data?.showSummary !== false;
  const showRange = data?.showRange !== false;
  const currency = data?.currency || "USD";
  const unit = data?.unit || "MT";

  const rows = buildRows(products);
  const totalRows = Math.max(rows.length, 1);
  const rowHeight = totalRows > 9 ? 74 : 82;

  const summary = showSummary ? computeMarketSummary(products) : null;
  const hasSummary = Boolean(summary);

  const status = data?.status || "draft";
  const ribbonText = STATUS_RIBBON[status] ?? STATUS_RIBBON.draft;
  const hasStatusRibbon = Boolean(ribbonText);

  const layout = computeLayout({ totalRows, rowHeight, hasSummary, hasStatusRibbon });

  // ---- background --------------------------------------------------
  parts.push(`
    <defs>
      <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="${COLORS.navyTop}"/>
        <stop offset="100%" stop-color="${COLORS.navyBottom}"/>
      </linearGradient>
    </defs>
    <rect x="0" y="0" width="${CANVAS_WIDTH}" height="${CANVAS_HEIGHT}" fill="url(#bg)"/>
  `);

  // ---- header ---------------------------------------------------------
  const title = data?.title || "نشرة أسعار الصادرات السودانية";
  const dateText = data?.bulletinDateDisplay || formatDisplayDate(data?.bulletinDate);

  const titleAreaW = 730; // 1fr column width given 210px logo col + 28px gap
  const titleX = CONTENT_RIGHT;
  const titleFontSize = fitFontSize(title, { max: 42, min: 34, weight: 700, maxWidth: titleAreaW });
  const dateFontSize = fitFontSize(dateText, { max: 25, min: 21, weight: 500, maxWidth: titleAreaW });

  parts.push(`
    <text x="${titleX}" y="66" text-anchor="end" font-family="${FONT_FAMILY}"
      font-size="${titleFontSize}" font-weight="700" fill="${COLORS.white}">${escapeXml(title)}</text>
    <text x="${titleX}" y="102" text-anchor="end" font-family="${FONT_FAMILY}"
      font-size="${dateFontSize}" font-weight="500" fill="${COLORS.textMuted}">${escapeXml(dateText)}</text>
  `);
  elements.push({ name: "header-title", left: titleX - titleAreaW, top: 20, right: titleX, bottom: 110 });

  const logoColX = CONTENT_LEFT; // 56 -> 266
  const logoColW = 210;
  const logoW = 190;
  const logoH = 110;
  const logoX = logoColX + (logoColW - logoW) / 2;
  const logoY = (layout.headerH - logoH) / 2;
  if (data?.logoUrl) {
    parts.push(`
      <image href="${escapeXml(data.logoUrl)}" x="${logoX}" y="${logoY}" width="${logoW}" height="${logoH}"
        preserveAspectRatio="xMidYMid meet"/>
    `);
    elements.push({ name: "header-logo", left: logoX, top: logoY, right: logoX + logoW, bottom: logoY + logoH });
  } else if (previewMode) {
    // Preview-only placeholder so the admin can see the slot; never emitted in the final export.
    parts.push(`
      <rect x="${logoColX}" y="${logoY}" width="${logoColW}" height="${logoH}" rx="8"
        fill="none" stroke="${COLORS.hairline}" stroke-dasharray="6 6"/>
      <text x="${logoColX + logoColW / 2}" y="${logoY + logoH / 2 + 6}" text-anchor="middle"
        font-family="${FONT_FAMILY}" font-size="14" fill="${COLORS.textMuted}">الشعار مفقود</text>
    `);
  }

  // gold divider under header
  parts.push(`
    <rect x="${CONTENT_LEFT}" y="${layout.dividerY}" width="${CONTENT_WIDTH}" height="3" fill="${COLORS.gold}"/>
  `);

  // status ribbon
  if (hasStatusRibbon) {
    parts.push(`
      <rect x="${CONTENT_LEFT}" y="${layout.alertTop}" width="${CONTENT_WIDTH}" height="${layout.alertH}" rx="8"
        fill="${COLORS.ribbonBg}" stroke="${COLORS.ribbonBorder}" stroke-width="1.5"/>
      <text x="${CANVAS_WIDTH / 2}" y="${layout.alertTop + layout.alertH / 2 + 6}" text-anchor="middle"
        font-family="${FONT_FAMILY}" font-size="18" font-weight="700" fill="${COLORS.ribbonText}">${escapeXml(ribbonText)}</text>
    `);
    elements.push({ name: "status-ribbon", left: CONTENT_LEFT, top: layout.alertTop, right: CONTENT_RIGHT, bottom: layout.alertTop + layout.alertH });
  }

  // ---- table ------------------------------------------------------------
  const tableHeaderY = layout.tableTop;
  const tableBodyY = tableHeaderY + layout.tableHeaderH;

  parts.push(`<rect x="${CONTENT_LEFT}" y="${tableHeaderY}" width="${CONTENT_WIDTH}" height="${layout.tableHeaderH}" fill="rgba(255,255,255,0.06)"/>`);

  const headerCenterY = tableHeaderY + layout.tableHeaderH / 2;
  parts.push(headerCell("المنتج", COL_PRODUCT_X, COL_PRODUCT_W, headerCenterY));
  parts.push(headerCell("النوع", COL_TYPE_X, COL_TYPE_W, headerCenterY));
  parts.push(headerCell("السعر الاسترشادي", COL_PRICE_X, COL_PRICE_W, headerCenterY - 6, `${currency}/${unit}`));
  parts.push(headerCell("التغير اليومي", COL_CHANGE_X, COL_CHANGE_W, headerCenterY));
  parts.push(headerCell("الاتجاه", COL_TREND_X, COL_TREND_W, headerCenterY));

  // column separators spanning the whole table
  const tableBottom = tableBodyY + totalRows * rowHeight;
  for (const x of [COL_CHANGE_X, COL_PRICE_X, COL_TYPE_X, COL_PRODUCT_X]) {
    parts.push(`<line x1="${x}" y1="${tableHeaderY}" x2="${x}" y2="${tableBottom}" stroke="${COLORS.hairline}"/>`);
  }

  let productRowStartY = tableBodyY;
  let rowCursor = 0;
  for (const product of products) {
    const types = product.types?.length
      ? product.types
      : [{ id: `${product.id}_pending`, name: "—", priceMin: null, priceMax: null, changePercent: null, approved: false }];
    const productTop = tableBodyY + rowCursor * rowHeight;
    const productH = types.length * rowHeight;

    types.forEach((type, idx) => {
      const rowTop = tableBodyY + rowCursor * rowHeight;
      // row separator (skip the merged product column region)
      if (rowCursor > 0) {
        parts.push(`<line x1="${CONTENT_LEFT}" y1="${rowTop}" x2="${COL_TYPE_X + COL_TYPE_W}" y2="${rowTop}" stroke="${COLORS.hairline}"/>`);
      }

      const incomplete = !type.approved || !Number.isFinite(type.priceMin) || !Number.isFinite(type.priceMax);

      // النوع
      parts.push(cellText(escapeXml(type.name), COL_TYPE_X, COL_TYPE_W, rowTop, rowHeight, 18, 500));

      // السعر
      if (incomplete) {
        parts.push(`
          <text x="${COL_PRICE_X + COL_PRICE_W / 2}" y="${rowTop + rowHeight / 2 + 6}" text-anchor="middle"
            font-family="${FONT_FAMILY}" font-size="16" font-weight="700" fill="${COLORS.flat}">${previewMode ? "بيانات غير مكتملة" : "—"}</text>
        `);
      } else {
        const showRangeForRow = showRange && type.priceMin !== type.priceMax;
        const mainY = showRangeForRow ? rowTop + rowHeight / 2 - 8 : rowTop + rowHeight / 2 + 6;
        parts.push(`
          <text x="${COL_PRICE_X + COL_PRICE_W / 2}" y="${mainY}" text-anchor="middle"
            font-family="${FONT_FAMILY}" font-size="28" font-weight="700" fill="${COLORS.white}">${formatMoney(type.priceMax)}</text>
        `);
        if (showRangeForRow) {
          parts.push(`
            <text x="${COL_PRICE_X + COL_PRICE_W / 2}" y="${rowTop + rowHeight / 2 + 20}" text-anchor="middle"
              font-family="${FONT_FAMILY}" font-size="14" fill="${COLORS.textMuted}">${formatMoney(type.priceMin)} – ${formatMoney(type.priceMax)}</text>
          `);
        }
      }

      // التغير + الاتجاه
      if (!incomplete && Number.isFinite(type.changePercent)) {
        const trend = trendOf(type.changePercent);
        const color = trend === "up" ? COLORS.up : trend === "down" ? COLORS.down : COLORS.flat;
        const arrow = trend === "up" ? "↑" : trend === "down" ? "↓" : "—";
        parts.push(`
          <text x="${COL_CHANGE_X + COL_CHANGE_W / 2}" y="${rowTop + rowHeight / 2 + 6}" text-anchor="middle"
            font-family="${FONT_FAMILY}" font-size="19" font-weight="700" fill="${color}">${formatChange(type.changePercent)}</text>
          <text x="${COL_TREND_X + COL_TREND_W / 2}" y="${rowTop + rowHeight / 2 + 10}" text-anchor="middle"
            font-family="${FONT_FAMILY}" font-size="26" font-weight="700" fill="${color}">${arrow}</text>
        `);
      } else {
        parts.push(`
          <text x="${COL_TREND_X + COL_TREND_W / 2}" y="${rowTop + rowHeight / 2 + 10}" text-anchor="middle"
            font-family="${FONT_FAMILY}" font-size="26" font-weight="700" fill="${COLORS.flat}">—</text>
        `);
      }

      rowCursor += 1;
    });

    // merged product cell, drawn once per product spanning `productH`
    const imgSize = 44;
    const hasImg = showImages && product.imageUrl;
    const textRightEdge = COL_PRODUCT_X + COL_PRODUCT_W - 16 - (hasImg ? imgSize + 10 : 0);
    const textMaxWidth = COL_PRODUCT_W - 32 - (hasImg ? imgSize + 10 : 0);
    const nameFontSize = fitFontSize(product.name, { max: 22, min: 16, weight: 700, maxWidth: textMaxWidth });

    parts.push(`<g>
      <clipPath id="clip-${escapeXml(product.id)}">
        <rect x="${COL_PRODUCT_X}" y="${productTop}" width="${COL_PRODUCT_W}" height="${productH}"/>
      </clipPath>
      <g clip-path="url(#clip-${escapeXml(product.id)})">
        <text x="${textRightEdge}" y="${productTop + productH / 2 + nameFontSize / 3}" text-anchor="end"
          font-family="${FONT_FAMILY}" font-size="${nameFontSize}" font-weight="700" fill="${COLORS.white}">${escapeXml(product.name)}</text>
        ${hasImg ? `<image href="${escapeXml(product.imageUrl)}" x="${COL_PRODUCT_X + COL_PRODUCT_W - 16 - imgSize}" y="${productTop + productH / 2 - imgSize / 2}" width="${imgSize}" height="${imgSize}" preserveAspectRatio="xMidYMid meet"/>` : ""}
      </g>
    </g>`);
    elements.push({ name: `product-cell-${product.id}`, left: COL_PRODUCT_X, top: productTop, right: COL_PRODUCT_X + COL_PRODUCT_W, bottom: productTop + productH });

    if (productTop > tableBodyY) {
      parts.push(`<line x1="${CONTENT_LEFT}" y1="${productTop}" x2="${CONTENT_RIGHT}" y2="${productTop}" stroke="${COLORS.hairline}" stroke-width="1.5"/>`);
    }
  }

  elements.push({ name: "table", left: CONTENT_LEFT, top: tableHeaderY, right: CONTENT_RIGHT, bottom: tableBottom });

  // ---- market summary -----------------------------------------------
  if (hasSummary) {
    const y = layout.summaryTop;
    const h = layout.summaryH;
    parts.push(`
      <rect x="${CONTENT_LEFT}" y="${y}" width="${CONTENT_WIDTH}" height="${h}" rx="10"
        fill="${COLORS.cardBg}" stroke="${COLORS.cardBorder}" stroke-width="1.5"/>
    `);
    if (summary.allFlat) {
      parts.push(`
        <text x="${CANVAS_WIDTH / 2}" y="${y + h / 2 + 7}" text-anchor="middle"
          font-family="${FONT_FAMILY}" font-size="20" font-weight="700" fill="${COLORS.cardText}">استقرار عام في الأسعار المسجلة اليوم</text>
      `);
    } else {
      const colW = CONTENT_WIDTH / 5;
      const stat = (idx, label, value, color) => {
        const cx = CONTENT_LEFT + colW * idx + colW / 2;
        return `
          <text x="${cx}" y="${y + 40}" text-anchor="middle" font-family="${FONT_FAMILY}" font-size="26" font-weight="700" fill="${color || COLORS.cardText}">${escapeXml(value)}</text>
          <text x="${cx}" y="${y + 68}" text-anchor="middle" font-family="${FONT_FAMILY}" font-size="15" fill="${COLORS.cardText}">${escapeXml(label)}</text>
        `;
      };
      parts.push(stat(4, "مرتفع", String(summary.up), COLORS.up));
      parts.push(stat(3, "متراجع", String(summary.down), COLORS.down));
      parts.push(stat(2, "مستقر", String(summary.flat), COLORS.flat));
      parts.push(stat(1, "أعلى ارتفاع", summary.topGainer ? `${summary.topGainer.productName} ${formatChange(summary.topGainer.changePercent)}` : "—", COLORS.up));
      parts.push(stat(0, "أعلى انخفاض", summary.topLoser ? `${summary.topLoser.productName} ${formatChange(summary.topLoser.changePercent)}` : "—", COLORS.down));
      for (let i = 1; i < 5; i++) {
        const x = CONTENT_LEFT + colW * i;
        parts.push(`<line x1="${x}" y1="${y + 14}" x2="${x}" y2="${y + h - 14}" stroke="rgba(11,42,74,0.12)"/>`);
      }
    }
    elements.push({ name: "market-summary", left: CONTENT_LEFT, top: y, right: CONTENT_RIGHT, bottom: y + h });
  }

  // ---- disclaimer -----------------------------------------------------
  const disclaimerText = data?.disclaimer || DEFAULT_DISCLAIMER;
  {
    const y = layout.disclaimerTop;
    const h = layout.disclaimerH;
    const fontSize = fitFontSize(disclaimerText, { max: 19, min: 18, weight: 500, maxWidth: CONTENT_WIDTH - 48 });
    parts.push(`
      <rect x="${CONTENT_LEFT}" y="${y}" width="${CONTENT_WIDTH}" height="${h}" rx="10"
        fill="${COLORS.cardBg}" stroke="${COLORS.cardBorder}" stroke-width="1.5"/>
      <text x="${CANVAS_WIDTH / 2}" y="${y + h / 2 + 6}" text-anchor="middle"
        font-family="${FONT_FAMILY}" font-size="${fontSize}" font-weight="500" fill="${COLORS.cardText}">${escapeXml(disclaimerText)}</text>
    `);
    elements.push({ name: "disclaimer", left: CONTENT_LEFT, top: y, right: CONTENT_RIGHT, bottom: y + h });
  }

  // ---- footer (pinned to the bottom, height reserved in the flow) -----
  {
    const y = layout.footerTop;
    const h = layout.footerH;
    const platformName = data?.title ? DEFAULT_PLATFORM_NAME : DEFAULT_PLATFORM_NAME;
    const tagline = data?.tagline || DEFAULT_TAGLINE;
    const website = data?.website || "www.sudanexport.com";
    const twitter = data?.twitter || "@SudanExport";

    parts.push(`<rect x="${CONTENT_LEFT}" y="${y}" width="${CONTENT_WIDTH}" height="3" fill="${COLORS.gold}"/>`);
    parts.push(`
      <text x="${CANVAS_WIDTH / 2}" y="${y + 42}" text-anchor="middle" font-family="${FONT_FAMILY}"
        font-size="24" font-weight="700" fill="${COLORS.white}">${escapeXml(platformName)}</text>
      <text x="${CANVAS_WIDTH / 2}" y="${y + 68}" text-anchor="middle" font-family="${FONT_FAMILY}"
        font-size="18" fill="${COLORS.textMuted}">${escapeXml(tagline)}</text>
      <text x="${CANVAS_WIDTH / 2}" y="${y + 106}" text-anchor="middle" font-family="${FONT_FAMILY}"
        font-size="17" fill="${COLORS.textMuted}">${escapeXml(website)}   •   ${escapeXml(twitter)}   •   Facebook   •   LinkedIn</text>
    `);
    elements.push({ name: "footer", left: CONTENT_LEFT, top: y, right: CONTENT_RIGHT, bottom: y + h });
  }

  // ---- overflow validation ---------------------------------------------
  const overflows = elements.filter(
    (el) => el.left < -0.5 || el.top < -0.5 || el.right > CANVAS_WIDTH + 0.5 || el.bottom > CANVAS_HEIGHT + 0.5
  );

  if (debug) {
    parts.push(debugOverlay(elements, overflows));
  }

  if (!previewMode && overflows.length > 0) {
    return {
      svg: "",
      blocked: true,
      errors: [`تجاوز حدود القالب: ${overflows.map((o) => o.name).join("، ")}`],
      overflows,
      width: CANVAS_WIDTH,
      height: CANVAS_HEIGHT,
    };
  }

  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${CANVAS_WIDTH}" height="${CANVAS_HEIGHT}"
    viewBox="0 0 ${CANVAS_WIDTH} ${CANVAS_HEIGHT}" dir="rtl">${parts.join("\n")}</svg>`;

  return {
    svg,
    blocked: false,
    errors: [],
    overflows,
    width: CANVAS_WIDTH,
    height: CANVAS_HEIGHT,
    meta: { totalRows, hasSummary, rowHeight },
  };
}

function headerCell(label, x, w, centerY, subLabel) {
  return `
    <text x="${x + w / 2}" y="${centerY + 6}" text-anchor="middle" font-family="${FONT_FAMILY}"
      font-size="19" font-weight="700" fill="${COLORS.gold}">${escapeXml(label)}</text>
    ${subLabel ? `<text x="${x + w / 2}" y="${centerY + 24}" text-anchor="middle" font-family="${FONT_FAMILY}" font-size="12" fill="${COLORS.textMuted}">${escapeXml(subLabel)}</text>` : ""}
  `;
}

function cellText(text, x, w, rowTop, rowHeight, fontSize, weight) {
  return `<text x="${x + w / 2}" y="${rowTop + rowHeight / 2 + fontSize / 3}" text-anchor="middle"
    font-family="${FONT_FAMILY}" font-size="${fontSize}" font-weight="${weight}" fill="${COLORS.white}">${text}</text>`;
}

function debugOverlay(elements, overflows) {
  const overflowNames = new Set(overflows.map((o) => o.name));
  return `<g font-family="${FONT_FAMILY}">
    <rect x="0" y="0" width="${CANVAS_WIDTH}" height="${CANVAS_HEIGHT}" fill="none" stroke="#38BDF8" stroke-width="2"/>
    <rect x="${CONTENT_LEFT}" y="0" width="${CONTENT_WIDTH}" height="${CANVAS_HEIGHT}" fill="none" stroke="#38BDF8" stroke-dasharray="4 4" stroke-width="1"/>
    ${elements
      .map((el) => {
        const bad = overflowNames.has(el.name);
        const color = bad ? "#F87171" : "#34D399";
        return `<rect x="${el.left}" y="${el.top}" width="${el.right - el.left}" height="${el.bottom - el.top}"
          fill="none" stroke="${color}" stroke-width="1.5"/>
          <text x="${el.left + 4}" y="${el.top + 14}" font-size="11" fill="${color}">${escapeXml(el.name)} ${Math.round(el.right - el.left)}×${Math.round(el.bottom - el.top)}</text>`;
      })
      .join("\n")}
  </g>`;
}

function formatDisplayDate(isoDate) {
  if (!isoDate) return "";
  const d = new Date(isoDate);
  if (Number.isNaN(d.getTime())) return String(isoDate);
  return d.toLocaleDateString("ar-EG-u-ca-gregory", { weekday: "long", year: "numeric", month: "long", day: "numeric" });
}
