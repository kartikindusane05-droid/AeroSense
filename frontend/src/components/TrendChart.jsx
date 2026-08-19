/**
 * frontend/src/components/TrendChart.jsx
 * ------------------------------------------
 * Pure-SVG responsive line chart for environmental time-series data.
 * Zero external chart dependencies — uses only React + SVG primitives.
 *
 * Features:
 *  - Smooth polyline with gradient area fill
 *  - X-axis time labels (adaptive: HH:MM for intraday, DD Mon for multi-day)
 *  - Y-axis value labels with auto-scaling
 *  - Optional threshold band (warning / critical)
 *  - Hover crosshair + tooltip showing timestamp + value
 *  - Loading / error / empty states
 *  - Fully responsive via viewBox + preserveAspectRatio
 */

import React, { useState, useRef, useCallback } from 'react';
import { Loader2, WifiOff, TrendingUp } from 'lucide-react';

// ─── Layout constants ──────────────────────────────────────────
const W         = 800;   // viewBox width
const H         = 260;   // viewBox height
const PAD_L     = 52;    // left  padding (y-axis labels)
const PAD_R     = 20;    // right padding
const PAD_T     = 18;    // top   padding
const PAD_B     = 42;    // bottom padding (x-axis labels)
const PLOT_W    = W - PAD_L - PAD_R;
const PLOT_H    = H - PAD_T - PAD_B;
const Y_TICKS   = 5;
const X_TICKS   = 6;

// ─── Helpers ───────────────────────────────────────────────────

function niceRange(min, max) {
  if (min === max) { return { lo: Math.max(0, min - 1), hi: max + 1 }; }
  const pad = (max - min) * 0.1;
  return { lo: Math.max(0, min - pad), hi: max + pad };
}

function formatXLabel(isoStr, spanHours) {
  const d = new Date(isoStr);
  if (spanHours <= 48) {
    return d.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', hour12: false, timeZone: 'Asia/Kolkata' });
  }
  return d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', timeZone: 'Asia/Kolkata' });
}

function formatTooltipTime(isoStr) {
  const d = new Date(isoStr);
  return d.toLocaleString('en-IN', {
    day: '2-digit', month: 'short',
    hour: '2-digit', minute: '2-digit',
    hour12: false,
    timeZone: 'Asia/Kolkata',
  }) + ' IST';
}

function toPlotCoords(points, lo, hi) {
  if (!points.length) return [];
  const tsMin = new Date(points[0].timestamp).getTime();
  const tsMax = new Date(points[points.length - 1].timestamp).getTime();
  const tsSpan = tsMax - tsMin || 1;
  const valSpan = hi - lo || 1;

  return points.map((p) => ({
    x: PAD_L + ((new Date(p.timestamp).getTime() - tsMin) / tsSpan) * PLOT_W,
    y: PAD_T + PLOT_H - ((p.value - lo) / valSpan) * PLOT_H,
    raw: p,
  }));
}

function polylinePoints(coords) {
  return coords.map((c) => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(' ');
}

function areaPoints(coords) {
  const top    = polylinePoints(coords);
  const bottom = [
    `${coords[coords.length - 1].x.toFixed(1)},${(PAD_T + PLOT_H).toFixed(1)}`,
    `${coords[0].x.toFixed(1)},${(PAD_T + PLOT_H).toFixed(1)}`,
  ].join(' ');
  return `${top} ${bottom}`;
}

// ─── Mini states ───────────────────────────────────────────────

function ChartLoading() {
  return (
    <div className="chart-state chart-state--loading" aria-busy="true" aria-live="polite">
      <Loader2 size={24} className="spin" />
      <span>Loading chart…</span>
    </div>
  );
}

function ChartError({ message }) {
  return (
    <div className="chart-state chart-state--error" role="alert">
      <WifiOff size={20} />
      <span>{message}</span>
    </div>
  );
}

function ChartEmpty({ metric }) {
  return (
    <div className="chart-state chart-state--empty">
      <TrendingUp size={24} />
      <span>No {metric} readings stored yet.</span>
    </div>
  );
}

// ─── Main chart ────────────────────────────────────────────────

export default function TrendChart({
  title,
  loading,
  error,
  data,             // TrendResponse from backend
  color   = '#00f2fe',
  warnThreshold  = null,   // draw a dashed warning line at this y value
  critThreshold  = null,   // draw a dashed critical line at this y value
  id      = 'trend-chart',
}) {
  const [tooltip, setTooltip] = useState(null);   // { x, y, coord }
  const svgRef = useRef(null);

  // ── Prepare data points safely before any hook dependencies ──
  const points = data?.data_points ? data.data_points.filter((p) => p.value !== null) : [];

  // ── Scale & coordinate calculations ─────────────────────────
  let lo = 0;
  let hi = 1;
  let spanHours = 0;
  let coords = [];
  let yTicks = [];
  let xTicks = [];

  if (points.length > 0) {
    const values = points.map((p) => p.value);
    const rawMin = Math.min(...values);
    const rawMax = Math.max(...values);
    const range = niceRange(rawMin, rawMax);
    lo = range.lo;
    hi = range.hi;

    const tsFirst = new Date(points[0].timestamp).getTime();
    const tsLast  = new Date(points[points.length - 1].timestamp).getTime();
    spanHours = (tsLast - tsFirst) / 3_600_000;

    coords = toPlotCoords(points, lo, hi);

    yTicks = Array.from({ length: Y_TICKS + 1 }, (_, i) => {
      const frac = i / Y_TICKS;
      const val  = lo + frac * (hi - lo);
      const y    = PAD_T + PLOT_H - frac * PLOT_H;
      return { val, y };
    });

    const step = Math.max(1, Math.floor(points.length / X_TICKS));
    xTicks = coords.filter((_, i) => i % step === 0 || i === coords.length - 1).slice(0, X_TICKS + 1);
  }

  // ── Hover handling (Hook declared unconditionally at top level) ─
  const handleMouseMove = useCallback((e) => {
    const svg  = svgRef.current;
    if (!svg || coords.length === 0) return;
    const rect = svg.getBoundingClientRect();
    const mx   = ((e.clientX - rect.left) / rect.width) * W;

    // Find nearest coord
    let nearest = null;
    let minDist = Infinity;
    for (const c of coords) {
      const d = Math.abs(c.x - mx);
      if (d < minDist) { minDist = d; nearest = c; }
    }
    if (nearest && minDist < 30) {
      setTooltip(nearest);
    } else {
      setTooltip(null);
    }
  }, [coords]);

  // ── Guard states (placed after all hooks) ────────────────────
  if (loading) return (
    <div className="trend-chart-wrapper" id={id}>
      <div className="trend-chart__title">{title}</div>
      <ChartLoading />
    </div>
  );

  if (error) return (
    <div className="trend-chart-wrapper" id={id}>
      <div className="trend-chart__title">{title}</div>
      <ChartError message={error} />
    </div>
  );

  if (!data || !data.data_points || data.data_points.length === 0 || points.length === 0) return (
    <div className="trend-chart-wrapper" id={id}>
      <div className="trend-chart__title">{title}</div>
      <ChartEmpty metric={data?.metric ?? title} />
    </div>
  );

  // ── Threshold Y coords ───────────────────────────────────────
  const valSpan = hi - lo || 1;
  function threshY(val) {
    return PAD_T + PLOT_H - ((val - lo) / valSpan) * PLOT_H;
  }

  const gradId  = `grad-${id}`;
  const clipId  = `clip-${id}`;
  const unit    = data.unit ?? '';

  return (
    <div className="trend-chart-wrapper" id={id} aria-label={`${title} time-series chart`}>
      <div className="trend-chart__title">{title}</div>

      <div className="trend-chart__svg-box">
        <svg
          ref={svgRef}
          viewBox={`0 0 ${W} ${H}`}
          preserveAspectRatio="xMidYMid meet"
          role="img"
          aria-label={`${title} trend`}
          onMouseMove={handleMouseMove}
          onMouseLeave={() => setTooltip(null)}
          style={{ width: '100%', height: 'auto', display: 'block', cursor: 'crosshair' }}
        >
          <defs>
            {/* Area gradient */}
            <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%"   stopColor={color} stopOpacity="0.28" />
              <stop offset="100%" stopColor={color} stopOpacity="0.02" />
            </linearGradient>
            {/* Clip to plot area */}
            <clipPath id={clipId}>
              <rect x={PAD_L} y={PAD_T} width={PLOT_W} height={PLOT_H} />
            </clipPath>
          </defs>

          {/* ── Grid lines ─────────────────────────────────── */}
          {yTicks.map(({ y }, i) => (
            <line
              key={i}
              x1={PAD_L} y1={y.toFixed(1)}
              x2={PAD_L + PLOT_W} y2={y.toFixed(1)}
              stroke="rgba(255,255,255,0.06)"
              strokeWidth="1"
            />
          ))}

          {/* ── Y axis labels ──────────────────────────────── */}
          {yTicks.map(({ val, y }, i) => (
            <text
              key={i}
              x={(PAD_L - 6).toFixed(1)}
              y={y.toFixed(1)}
              textAnchor="end"
              dominantBaseline="middle"
              fontSize="10"
              fill="rgba(156,163,175,0.9)"
              fontFamily="Inter, sans-serif"
            >
              {val < 10 ? val.toFixed(1) : Math.round(val)}
            </text>
          ))}

          {/* ── X axis labels ──────────────────────────────── */}
          {xTicks.map((c, i) => (
            <text
              key={i}
              x={c.x.toFixed(1)}
              y={(PAD_T + PLOT_H + 14).toFixed(1)}
              textAnchor="middle"
              fontSize="9.5"
              fill="rgba(156,163,175,0.8)"
              fontFamily="Inter, sans-serif"
            >
              {formatXLabel(c.raw.timestamp, spanHours)}
            </text>
          ))}

          {/* ── Unit label ─────────────────────────────────── */}
          <text
            x={PAD_L - 6}
            y={PAD_T - 6}
            textAnchor="end"
            fontSize="9"
            fill="rgba(156,163,175,0.6)"
            fontFamily="Inter, sans-serif"
          >
            {unit}
          </text>

          {/* ── Threshold bands ────────────────────────────── */}
          {warnThreshold !== null && warnThreshold >= lo && warnThreshold <= hi && (
            <line
              x1={PAD_L} y1={threshY(warnThreshold).toFixed(1)}
              x2={PAD_L + PLOT_W} y2={threshY(warnThreshold).toFixed(1)}
              stroke="#f59e0b" strokeWidth="1" strokeDasharray="4 3" opacity="0.7"
              clipPath={`url(#${clipId})`}
            />
          )}
          {critThreshold !== null && critThreshold >= lo && critThreshold <= hi && (
            <line
              x1={PAD_L} y1={threshY(critThreshold).toFixed(1)}
              x2={PAD_L + PLOT_W} y2={threshY(critThreshold).toFixed(1)}
              stroke="#ef4444" strokeWidth="1" strokeDasharray="4 3" opacity="0.7"
              clipPath={`url(#${clipId})`}
            />
          )}

          {/* ── Area fill ──────────────────────────────────── */}
          <polygon
            points={areaPoints(coords)}
            fill={`url(#${gradId})`}
            clipPath={`url(#${clipId})`}
          />

          {/* ── Line ───────────────────────────────────────── */}
          <polyline
            points={polylinePoints(coords)}
            fill="none"
            stroke={color}
            strokeWidth="2"
            strokeLinejoin="round"
            strokeLinecap="round"
            clipPath={`url(#${clipId})`}
          />

          {/* ── Data dots (only when ≤ 30 points) ─────────── */}
          {coords.length <= 30 && coords.map((c, i) => (
            <circle
              key={i}
              cx={c.x.toFixed(1)}
              cy={c.y.toFixed(1)}
              r="3"
              fill={color}
              opacity="0.7"
              clipPath={`url(#${clipId})`}
            />
          ))}

          {/* ── Hover crosshair + tooltip ──────────────────── */}
          {tooltip && (
            <>
              {/* Vertical crosshair */}
              <line
                x1={tooltip.x.toFixed(1)} y1={PAD_T}
                x2={tooltip.x.toFixed(1)} y2={(PAD_T + PLOT_H).toFixed(1)}
                stroke="rgba(255,255,255,0.25)"
                strokeWidth="1"
                strokeDasharray="3 3"
              />
              {/* Highlighted dot */}
              <circle
                cx={tooltip.x.toFixed(1)}
                cy={tooltip.y.toFixed(1)}
                r="5"
                fill={color}
                stroke="rgba(255,255,255,0.5)"
                strokeWidth="1.5"
              />
              {/* Tooltip box — flip left if near right edge */}
              {(() => {
                const nearRight = tooltip.x > W - PAD_R - 140;
                const tx = nearRight ? tooltip.x - 140 : tooltip.x + 10;
                const ty = Math.max(PAD_T + 4, Math.min(tooltip.y - 28, PAD_T + PLOT_H - 40));
                return (
                  <g>
                    <rect
                      x={tx} y={ty}
                      width="130" height="38"
                      rx="6"
                      fill="rgba(11,15,25,0.92)"
                      stroke="rgba(255,255,255,0.12)"
                      strokeWidth="1"
                    />
                    <text
                      x={tx + 8} y={ty + 14}
                      fontSize="9.5" fill="rgba(156,163,175,0.9)"
                      fontFamily="Inter, sans-serif"
                    >
                      {formatTooltipTime(tooltip.raw.timestamp)}
                    </text>
                    <text
                      x={tx + 8} y={ty + 28}
                      fontSize="12" fontWeight="600" fill="white"
                      fontFamily="Inter, sans-serif"
                    >
                      {tooltip.raw.value !== null ? `${tooltip.raw.value.toFixed(2)} ${unit}` : '—'}
                    </text>
                  </g>
                );
              })()}
            </>
          )}

          {/* ── Axes ───────────────────────────────────────── */}
          {/* Y axis */}
          <line
            x1={PAD_L} y1={PAD_T}
            x2={PAD_L} y2={(PAD_T + PLOT_H).toFixed(1)}
            stroke="rgba(255,255,255,0.12)"
            strokeWidth="1"
          />
          {/* X axis */}
          <line
            x1={PAD_L} y1={(PAD_T + PLOT_H).toFixed(1)}
            x2={(PAD_L + PLOT_W).toFixed(1)} y2={(PAD_T + PLOT_H).toFixed(1)}
            stroke="rgba(255,255,255,0.12)"
            strokeWidth="1"
          />
        </svg>
      </div>

      {/* Legend for thresholds */}
      {(warnThreshold !== null || critThreshold !== null) && (
        <div className="chart-legend">
          {warnThreshold !== null && (
            <span className="chart-legend__item chart-legend__item--warn">
              ── Warning ({warnThreshold})
            </span>
          )}
          {critThreshold !== null && (
            <span className="chart-legend__item chart-legend__item--crit">
              ── Critical ({critThreshold})
            </span>
          )}
        </div>
      )}
    </div>
  );
}
