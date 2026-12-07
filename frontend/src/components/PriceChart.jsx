import React from 'react';

export default function PriceChart({ series = [], symbol = 'BTC' }) {
  if (!series || series.length < 2) {
    return <div className="muted">No price data available.</div>;
  }

  const width = 640;
  const height = 210;
  const padX = 14;
  const padY = 18;

  const closes = series.map((p) => p.close);
  const minVal = Math.min(...closes);
  const maxVal = Math.max(...closes);
  const range = maxVal - minVal || 1;

  const points = series.map((p, idx) => {
    const x = padX + (idx / (series.length - 1)) * (width - padX * 2);
    const y = height - padY - ((p.close - minVal) / range) * (height - padY * 2);
    return { x, y, ...p };
  });

  const linePath = points
    .map((pt, i) => `${i === 0 ? 'M' : 'L'} ${pt.x.toFixed(1)} ${pt.y.toFixed(1)}`)
    .join(' ');
  const areaPath = `${linePath} L ${points[points.length - 1].x.toFixed(1)} ${height - padY} L ${points[0].x.toFixed(1)} ${height - padY} Z`;

  const isUp = closes[closes.length - 1] >= closes[0];
  const strokeColor = isUp ? '#10b981' : '#f43f5e';
  const fillId = `grad-${symbol}-${isUp ? 'up' : 'down'}`;

  return (
    <div className="chart-wrap">
      <div className="chart-header">
        <span>{symbol} — 60-Day Daily Close (USD)</span>
        <span className="chart-range">
          {series[0].date} → {series[series.length - 1].date}
        </span>
      </div>
      <svg viewBox={`0 0 ${width} ${height}`} className="price-svg" role="img" aria-label={`${symbol} 60-day price chart`}>
        <defs>
          <linearGradient id={fillId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={strokeColor} stopOpacity="0.32" />
            <stop offset="100%" stopColor={strokeColor} stopOpacity="0.0" />
          </linearGradient>
        </defs>
        <path d={areaPath} fill={`url(#${fillId})`} />
        <path d={linePath} fill="none" stroke={strokeColor} strokeWidth="2.5" strokeLinejoin="round" />
        <circle
          cx={points[points.length - 1].x}
          cy={points[points.length - 1].y}
          r="4"
          fill={strokeColor}
        />
      </svg>
      <div className="chart-footer">
        <span>Low: ${minVal.toLocaleString()}</span>
        <span>High: ${maxVal.toLocaleString()}</span>
        <span>Latest: ${closes[closes.length - 1].toLocaleString()}</span>
      </div>
    </div>
  );
}
