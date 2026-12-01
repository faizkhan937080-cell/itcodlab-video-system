// Integrity Hospital health-test explainer (template 'health30'): 30 test tiles, 6 rows, clinical 2.5D UI. Pure Remotion (no stills, no zoom tricks).
// Fork of Saas30.tsx; every number (times, grid, sizes) comes from health30/health30.json, the SAME file scripts/health30_check.py reads.
// Icons: health30/icons.json (npm @iconify-json/mdi Apache-2.0, @iconify-json/healthicons MIT). Logo: brand/integrity-logo-v2.png (cropped in CSS, never edited).
import React from 'react';
import {AbsoluteFill, Img, random, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Caret} from '../ext/remocn/caret';
import {SkeletonBlock} from '../ext/remocn/skeleton-block';
import {FONTS} from '../ext/fonts';
import C from './health30/health30.json';
import ICONS from './health30/icons.json';

type App = {id: string; name: string; color: string};
type Row = {id: string; cmd: string; in: number; acts: number[]; apps: App[]};
const ROWS = C.rows as Row[];
const EV = C.ev as any;
const L = C.layout as any;
const EMER = '#10B981';
const MINT = '#6EE7B7';
const INK = '#111827';
const MUTED = '#6B7280';
const GRAD = 'linear-gradient(100deg,#065F46,#10B981 55%,#34D399)';

const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
const easeOut = (x: number) => 1 - Math.pow(1 - clamp01(x), 3);
const easeIn = (x: number) => Math.pow(clamp01(x), 3);
const easeIO = (x: number) => { const k = clamp01(x); return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; };
const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
const outT = (r: number) => (r < ROWS.length - 1 ? ROWS[r + 1].in - 0.1 : 1e9);
export const allActs = ROWS.flatMap((r) => r.acts);

// ---------- geometry (also read by health30_check.py through the same json) ----------
export const cellPos = (r: number, c: number, mode: 'm' | 'f') => {
  const g = mode === 'm' ? C.matrix : C.final;
  const pitch = g.cell + g.gap;
  return {x: g.cx + (c - 2) * pitch, y: g.cy + (r - 2.5) * pitch, size: g.cell};
};
export const heroPos = (c: number) => ({x: 540 + (c - 2) * (C.hero.tile + C.hero.gap), y: C.hero.y, size: C.hero.tile});
const orbitAt = (i: number, t: number) => {
  const O = C.orbit;
  const th = (i / 30) * Math.PI * 2 + random(`oa${i}`) * 0.32 + 0.16 * (t - EV.burst);
  const j = 0.66 + 0.34 * random(`or${i}`);
  const depth = i % 3; // 0 near, 1 mid, 2 far
  return {x: O.cx + O.rx * j * Math.cos(th), y: O.cy + O.ry * j * Math.sin(th), size: O.tile * (1.08 - 0.12 * depth), depth};
};
const tiltOf = (i: number, t: number) => (random(`ot${i}`) * 30 - 15) * (0.8 + 0.2 * Math.sin(t * 1.3 + i));

// ---------- small parts ----------
const Brackets: React.FC<{w: number; h: number; pad: number; len?: number; thick?: number; color?: string; op?: number}> = ({w, h, pad, len = 22, thick = 4, color = '#065F46', op = 1}) => {
  const base: React.CSSProperties = {position: 'absolute', width: len, height: len, borderStyle: 'solid', borderColor: color, borderWidth: 0};
  return (
    <div style={{position: 'absolute', left: -pad, top: -pad, width: w + pad * 2, height: h + pad * 2, opacity: op, pointerEvents: 'none'}}>
      <div style={{...base, left: 0, top: 0, borderLeftWidth: thick, borderTopWidth: thick, borderTopLeftRadius: 6}} />
      <div style={{...base, right: 0, top: 0, borderRightWidth: thick, borderTopWidth: thick, borderTopRightRadius: 6}} />
      <div style={{...base, left: 0, bottom: 0, borderLeftWidth: thick, borderBottomWidth: thick, borderBottomLeftRadius: 6}} />
      <div style={{...base, right: 0, bottom: 0, borderRightWidth: thick, borderBottomWidth: thick, borderBottomRightRadius: 6}} />
    </div>
  );
};

const Ico: React.FC<{id: string; size: number; color?: string}> = ({id, size, color = INK}) => {
  const ic = (ICONS as any)[id];
  return <svg width={size} height={size} viewBox={`0 0 ${ic.w} ${ic.h}`} style={{color, display: 'block'}} dangerouslySetInnerHTML={{__html: ic.body}} />;
};

// Logo v2 is a 245x206 PNG with white padding and an opaque white ground: crop to the artwork in CSS, multiply blend removes the white. Colours untouched.
const LOGO = 'brand/integrity-logo-v2.png';
const Logo: React.FC<{w: number; style?: React.CSSProperties}> = ({w, style}) => {
  const bx = 63, by = 84, bw = 120, bh = 40, s = w / bw;
  return (
    <div style={{position: 'relative', width: w, height: bh * s, overflow: 'hidden', mixBlendMode: 'multiply', ...style}}>
      <Img src={staticFile(LOGO)} style={{position: 'absolute', left: -bx * s, top: -by * s, width: 245 * s, height: 206 * s, maxWidth: 'none'}} />
    </div>
  );
};
const LogoMark: React.FC<{size: number}> = ({size}) => { // the two-figure symbol only (avatar)
  const bx = 64, by = 84, bw = 42, bh = 30, s = (size * 0.8) / bw;
  return (
    <div style={{position: 'relative', width: bw * s, height: bh * s, overflow: 'hidden', mixBlendMode: 'multiply'}}>
      <Img src={staticFile(LOGO)} style={{position: 'absolute', left: -bx * s, top: -by * s, width: 245 * s, height: 206 * s, maxWidth: 'none'}} />
    </div>
  );
};

type Pose = {x: number; y: number; size: number; rot: number; blur: number; gray: number; op: number; glow: number; pop: number; label: number};

const Tile: React.FC<{app: App; p: Pose}> = ({app, p}) => {
  if (p.op <= 0.003 || p.size < 2) return null;
  const s = p.size;
  return (
    <div style={{position: 'absolute', left: p.x - s / 2, top: p.y - s / 2, width: s, height: s, borderRadius: s * 0.2, background: '#fff',
      boxShadow: `0 ${s * 0.12}px ${s * 0.3}px rgba(17,24,39,0.10), 0 2px 6px rgba(17,24,39,0.06)` + (p.glow > 0 ? `, 0 0 0 ${2.5 * p.glow}px ${EMER}, 0 0 ${40 * p.glow}px rgba(52,211,153,${0.6 * p.glow})` : ''),
      transform: `rotate(${p.rot}deg) scale(${p.pop})`, opacity: p.op, filter: p.blur > 0.05 ? `blur(${p.blur}px)` : undefined,
      display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
      <div style={{width: s * 0.7, height: s * 0.7, borderRadius: s * 0.7, background: app.color + '1F', display: 'flex', alignItems: 'center', justifyContent: 'center',
        filter: `grayscale(${p.gray})`, opacity: 1 - 0.55 * p.gray}}>
        <Ico id={app.id} size={s * 0.48} color={app.color} />
      </div>
    </div>
  );
};

const Sparkles: React.FC<{x: number; y: number; size: number; t0: number; t: number; seed: string}> = ({x, y, size, t0, t, seed}) => {
  const u = (t - t0) / 0.7;
  if (u < 0 || u > 1) return null;
  const cols = ['#34D399', '#10B981', '#065F46', '#6EE7B7'];
  return (
    <>
      {Array.from({length: 9}).map((_, k) => {
        const a = (k / 9) * Math.PI * 2 + random(`${seed}a${k}`) * 0.4;
        const d = size * 0.55 + (14 + 52 * random(`${seed}d${k}`)) * easeOut(u);
        const sz = (6 + 5 * random(`${seed}s${k}`)) * (1 - u * 0.7);
        return <div key={k} style={{position: 'absolute', left: x + Math.cos(a) * d - sz / 2, top: y + Math.sin(a) * d + 10 * u * u - sz / 2, width: sz, height: sz, background: cols[k % cols.length], borderRadius: 1, opacity: 1 - u * u, transform: `rotate(${45 + u * 90}deg)`}} />;
      })}
    </>
  );
};

// ---------- tile pose by time ----------
const poseOf = (r: number, c: number, t: number, fps: number): Pose => {
  const i = r * 5 + c;
  const base: Pose = {x: 540, y: 960, size: 0, rot: 0, blur: 0, gray: 0, op: 1, glow: 0, pop: 1, label: 0};
  const row = ROWS[r];
  const a = row.acts[c];
  const actU = (t - a) / 0.4;
  const active = t >= a;
  const pop = active && actU < 1 ? 1 + 0.12 * Math.sin(Math.PI * easeOut(actU)) : 1;
  const heroP = heroPos(c);
  // finale: full-colour matrix, row 6 slots in
  if (t >= EV.finale) {
    const cell = cellPos(r, c, 'f');
    const k = spring({frame: (t - EV.finale - 0.045 * (5 - r) - 0.012 * c) * fps, fps, config: {damping: 17, stiffness: 95, mass: 0.9}});
    const from = r === 5 ? heroP : {x: lerp(540, cell.x, 1.3) , y: lerp(790, cell.y, 1.3), size: cell.size * 1.5};
    const dim = r === 3 ? 1 : lerp(1, 0.25, easeIO((t - (EV.sweep + 0.25)) / 0.45));
    return {...base, x: lerp(from.x, cell.x, k), y: lerp(from.y, cell.y, k), size: lerp(from.size, cell.size, k), gray: 0, op: (r === 5 ? 1 : clamp01(k * 2)) * dim, glow: r === 3 && t > EV.sweep + 0.3 ? 0.45 : 0};
  }
  // before the hero shelf: orbit / matrix
  if (t < EV.collapse) {
    const o = orbitAt(i, t);
    const bp = easeOut((t - EV.burst - 0.012 * i) / 1.05);
    if (t < EV.snap) {
      return {...base, x: lerp(540, o.x, bp), y: lerp(960, o.y, bp), size: o.size * bp, rot: tiltOf(i, t) * bp, blur: [0, 1.2, 2.4][o.depth] * bp, op: t < EV.burst ? 0 : 1};
    }
    const cell = cellPos(r, c, 'm');
    const ts = EV.snap + 0.014 * i;
    const oSnap = orbitAt(i, Math.min(t, ts));
    const k = spring({frame: (t - ts) * fps, fps, config: {damping: 13, stiffness: 130, mass: 0.9}});
    const rot = tiltOf(i, Math.min(t, ts)) * (1 - clamp01(k));
    return {...base, x: lerp(oSnap.x, cell.x, k), y: lerp(oSnap.y, cell.y, k), size: lerp(oSnap.size, cell.size, k), rot, blur: [0, 1.2, 2.4][o.depth] * (1 - clamp01(k * 1.4)), op: 1};
  }
  const cell = cellPos(r, c, 'm');
  if (r > 0 && t < row.in) {
    // rows 2-6 dissolve downward, then wait outside the shelf
    const d = clamp01((t - EV.collapse - 0.05 * r) / 0.55);
    return {...base, x: cell.x, y: cell.y + 150 * easeIn(d), size: cell.size, op: 1 - d};
  }
  if (r === 0 && t < row.in + 0.3) {
    const q = easeIO((t - EV.collapse) / 0.75);
    return {...base, x: lerp(cell.x, heroP.x, q), y: lerp(cell.y, heroP.y, q), size: lerp(cell.size, heroP.size, q), gray: q, op: lerp(1, 0.9, q)};
  }
  // hero shelf (grayscale until activated)
  const g = active ? 0 : 1;
  return {...base, x: heroP.x, y: heroP.y, size: heroP.size, gray: g, op: 1, glow: active ? easeOut((t - a) / 0.25) : 0, pop, label: active ? easeOut((t - a) / 0.25) : 0};
};


// ---------- cards ----------
const slideUp = (t: number, t0: number, fps: number) => {
  const k = spring({frame: (t - t0) * fps, fps, config: {damping: 18, stiffness: 120, mass: 0.9}});
  return {k, style: {transform: `translateY(${(1 - k) * 190}px)`, opacity: clamp01((t - t0) * 5)} as React.CSSProperties};
};
const CARD: React.CSSProperties = {position: 'absolute', left: 90, width: 900, top: L.card_top, height: L.card_h, background: '#fff', borderRadius: 36,
  boxShadow: '0 30px 70px rgba(17,24,39,0.13), 0 4px 12px rgba(17,24,39,0.06)', fontFamily: FONTS['Inter'], overflow: 'hidden'};
const Dot: React.FC<{c: string; s?: number}> = ({c, s = 26}) => <div style={{width: s, height: s, borderRadius: s, background: c, boxShadow: `0 0 0 7px ${c}2A`, flexShrink: 0}} />;
const Pill: React.FC<{bg: string; fg: string; children: React.ReactNode; size?: number; style?: React.CSSProperties}> = ({bg, fg, children, size = 26, style}) => (
  <div style={{padding: '6px 22px', borderRadius: 20, background: bg, color: fg, fontSize: size, fontWeight: 800, whiteSpace: 'nowrap', ...style}}>{children}</div>
);
const Hair: React.FC<{m?: string}> = ({m = '0 44px'}) => <div style={{margin: m, height: 2, background: '#F3F4F6'}} />;

const LabCard: React.FC<{t: number; fps: number}> = ({t, fps}) => {
  const {style} = slideUp(t, EV.report, fps);
  const fixed = clamp01((t - EV.fixed) / 0.45);
  const [s0, s1] = EV.scan;
  const scan = clamp01((t - s0) / (s1 - s0));
  const dim = t > EV.teaser[0] ? 1 - 0.7 * clamp01((t - EV.teaser[0]) / 0.2) : 1;
  const red = '#EF4444', green = '#22C55E';
  const spin = Math.sin((t - EV.report) * 2.2) * 38;
  return (
    <div style={{...CARD, ...style, opacity: (style.opacity as number) * dim}}>
      <div style={{padding: '34px 44px 0', display: 'flex', alignItems: 'center', justifyContent: 'space-between'}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 14}}>
          <div style={{width: 14, height: 14, borderRadius: 4, background: EMER}} />
          <span style={{fontSize: 30, fontWeight: 700, color: MUTED}}>energy-panel · lab report</span>
        </div>
        <div style={{perspective: 500}}><div style={{transform: `rotateY(${spin}deg)`}}><Logo w={118} /></div></div>
      </div>
      <div style={{margin: '24px 44px 0', height: 2, background: '#F3F4F6'}} />
      <div style={{position: 'relative', margin: '28px 44px 0', height: 170, borderRadius: 26, background: fixed > 0.5 ? '#F0FDF4' : '#FEF2F2', padding: '0 34px', display: 'flex', alignItems: 'center', gap: 24}}>
        <Dot c={fixed > 0.5 ? green : red} />
        <div style={{position: 'relative', flex: 1, height: 110}}>
          <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', fontSize: 33, lineHeight: 1.22, fontWeight: 800, color: '#B91C1C', opacity: 1 - fixed, filter: `blur(${fixed * 6}px)`}}>
            Low Energy — Ferritin: 8 ng/mL · Vit D: 14
          </div>
          <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', fontSize: 33, lineHeight: 1.22, fontWeight: 800, color: '#15803D', opacity: fixed, filter: `blur(${(1 - fixed) * 6}px)`}}>
            Root Cause Found — Actionable fix · 0 guesswork
          </div>
        </div>
      </div>
      <div style={{display: 'flex', gap: 16, margin: '30px 44px 0'}}>
        {[['Ferritin', '8 ng/mL', 'LOW'], ['Vitamin D', '14', 'LOW']].map(([n, v, f]) => (
          <div key={n} style={{padding: '12px 24px', borderRadius: 18, background: '#F3F4F6', fontSize: 27, fontWeight: 700, color: '#374151', display: 'flex', gap: 12, alignItems: 'center'}}>
            {n} <span style={{color: INK, fontWeight: 800}}>{v}</span>
            <span style={{fontSize: 21, fontWeight: 800, padding: '2px 12px', borderRadius: 12, background: fixed > 0.5 ? '#DCFCE7' : '#FEE2E2', color: fixed > 0.5 ? '#15803D' : '#B91C1C'}}>{fixed > 0.5 ? 'PLAN' : f}</span>
          </div>
        ))}
      </div>
      <div style={{margin: '26px 44px 0', display: 'flex', flexDirection: 'column', gap: 12}}>
        <SkeletonBlock width="92%" height={14} radius={7} /><SkeletonBlock width="68%" height={14} radius={7} />
      </div>
      {scan > 0 && scan < 1 ? (
        <div style={{position: 'absolute', left: 0, right: 0, top: 90 + scan * 380, height: 4, background: `linear-gradient(90deg, transparent, ${EMER}, transparent)`, boxShadow: `0 0 26px 8px rgba(16,185,129,0.5)`, opacity: Math.sin(Math.PI * scan)}} />
      ) : null}
    </div>
  );
};

const Teaser: React.FC<{t: number; fps: number}> = ({t, fps}) => {
  const [a, b] = EV.teaser;
  if (t < a || t > b + 0.1) return null;
  const k = spring({frame: (t - a) * fps, fps, config: {damping: 13, stiffness: 190, mass: 0.7}});
  const out = clamp01((t - (b - 0.12)) / 0.2);
  const ics = [['t3t4', '#8B5CF6'], ['insulin', '#2563EB'], ['cortisol', '#F59E0B'], ['pcos', '#DB2777'], ['prolactin', '#0D9488']];
  return (
    <div style={{position: 'absolute', left: 130, width: 820, top: 780, height: 300, borderRadius: 36, background: '#fff', transform: `scale(${(0.7 + 0.3 * k) * (1 - 0.06 * out)})`, opacity: (1 - out) * clamp01((t - a) * 8),
      boxShadow: '0 34px 80px rgba(17,24,39,0.20), 0 0 0 3px #6EE7B7', fontFamily: FONTS['Inter'], display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 26}}>
      <div style={{position: 'relative', padding: '8px 30px', borderRadius: 18, background: GRAD, color: '#fff', fontSize: 38, fontWeight: 800}}>
        /hormones
        <Brackets w={196} h={56} pad={12} len={16} thick={4} />
      </div>
      <div style={{display: 'flex', gap: 18, alignItems: 'center'}}>
        {ics.map(([x, c]) => (
          <div key={x} style={{width: 88, height: 88, borderRadius: 22, background: '#fff', boxShadow: '0 8px 20px rgba(17,24,39,0.12)', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
            <Ico id={x} size={50} color={c} />
          </div>
        ))}
        <svg width="64" height="84" viewBox="0 0 64 84" style={{transform: `translateY(${Math.sin((t - a) * 14) * 4}px)`}}>
          <path d="M32 8v56M12 46l20 22 20-22" stroke="#22C55E" strokeWidth="9" fill="none" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </div>
    </div>
  );
};

const HEART_TXT = 'Early cholesterol & sugar trends checked. Preventive plan is ready before...';
const HeartCard: React.FC<{t: number; fps: number}> = ({t, fps}) => {
  const {style} = slideUp(t, EV.heart, fps);
  const [t0, t1] = EV.typing;
  const n = Math.floor(HEART_TXT.length * clamp01((t - t0) / (t1 - t0)));
  const pop = spring({frame: (t - EV.clear) * fps, fps, config: {damping: 10, stiffness: 220, mass: 0.6}});
  const beat = clamp01((t - EV.heart) / 1.0);
  return (
    <div style={{...CARD, ...style}}>
      <div style={{padding: '36px 44px 0', display: 'flex', alignItems: 'center', justifyContent: 'space-between'}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 18}}>
          <div style={{width: 70, height: 70, borderRadius: 22, background: '#ECFDF5', display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${1 + 0.07 * Math.sin(t * 9)})`}}><Ico id="heartpulse" size={44} color={EMER} /></div>
          <span style={{fontSize: 37, fontWeight: 800, color: INK}}>Preventive Heart Summary</span>
        </div>
        <div style={{transform: `scale(${t >= EV.clear ? pop : 0})`, transformOrigin: 'right top'}}><Pill bg="#DCFCE7" fg="#15803D" size={28} style={{boxShadow: '0 6px 16px rgba(34,197,94,0.3)'}}>Clear</Pill></div>
      </div>
      <svg width="812" height="96" viewBox="0 0 812 96" style={{margin: '14px 44px 0', display: 'block'}}>
        <path d="M0 52H210l22-40 30 78 26-62 18 24H560l22-34 30 66 24-52 14 18H812" stroke={EMER} strokeWidth="5" fill="none" strokeLinecap="round" strokeLinejoin="round" strokeDasharray="1500" strokeDashoffset={1500 * (1 - easeOut(beat))} opacity="0.85" />
      </svg>
      <div style={{margin: '10px 44px 0', fontSize: 35, lineHeight: 1.38, fontWeight: 600, color: '#1F2937', height: 150}}>
        {HEART_TXT.slice(0, n)}
        <Caret color={EMER} width={4} height={38} radius={2} blink={n >= HEART_TXT.length || n === 0} blinkPerSecond={2} marginLeft={3} style={{verticalAlign: 'text-bottom'}} />
      </div>
      <div style={{position: 'absolute', right: 40, bottom: 28, display: 'flex', alignItems: 'center', gap: 14}}>
        <span style={{fontSize: 24, fontWeight: 600, color: MUTED}}>guided by Integrity Hospital</span>
        <Logo w={92} />
      </div>
    </div>
  );
};

const GUT = [['Morning acidity', 'Checked', '#15803D', '#DCFCE7'], ['Post-meal bloating', 'Flagged', '#B45309', '#FEF3C7'], ['Fatty liver scan', 'Scheduled', '#1D4ED8', '#DBEAFE']];
const GutCard: React.FC<{t: number; fps: number}> = ({t, fps}) => {
  const {style} = slideUp(t, EV.gut, fps);
  const fl = easeOut((t - EV.flag) / 0.4);
  return (
    <div style={{...CARD, ...style}}>
      <div style={{padding: '36px 44px 0', display: 'flex', alignItems: 'center', justifyContent: 'space-between'}}>
        <span style={{fontSize: 38, fontWeight: 800, color: INK}}>Symptom tracker</span>
        <span style={{fontSize: 26, fontWeight: 600, color: MUTED}}>3 items</span>
      </div>
      <div style={{height: 26}} />
      {GUT.map(([n, s, fg, bg], i) => {
        const u = easeOut((t - (EV.gut + 0.15 + i * 0.14)) / 0.4);
        const hot = i === 1;
        return (
          <div key={n} style={{position: 'relative', margin: '0 28px', height: 108, borderTop: i ? '2px solid #E5E7EB' : '2px solid #E5E7EB', borderBottom: i === 2 ? '2px solid #E5E7EB' : undefined, opacity: u, transform: `translateX(${(1 - u) * 50}px)`,
            display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 20px', borderRadius: hot ? 18 : 0, background: hot ? `rgba(254,243,199,${0.9 * fl})` : 'transparent', boxShadow: hot && fl > 0 ? `inset 8px 0 0 rgba(245,158,11,${fl})` : undefined}}>
            <span style={{fontSize: 35, fontWeight: 700, color: INK}}>{n}</span>
            <Pill bg={bg} fg={fg} size={27}>{s}</Pill>
          </div>
        );
      })}
    </div>
  );
};

const BIO = [{n: 'Fasting Insulin', v: 18.4, s: 'High', fg: '#B91C1C', bg: '#FEE2E2'}, {n: 'Morning Cortisol', v: 24.2, s: 'Elevated', fg: '#B45309', bg: '#FEF3C7'}, {n: 'Thyroid TSH', v: 6.4, s: 'Borderline', fg: '#A16207', bg: '#FEF9C3'}];
const BioCard: React.FC<{t: number; fps: number}> = ({t, fps}) => {
  const {style} = slideUp(t, EV.bio, fps);
  const w = clamp01((t - EV.total) / 0.55);
  const pop = spring({frame: (t - EV.total - 0.3) * fps, fps, config: {damping: 11, stiffness: 190, mass: 0.6}});
  return (
    <div style={{...CARD, ...style}}>
      <div style={{padding: '36px 44px 0', fontSize: 40, fontWeight: 800, color: INK}}>What's actually behind it</div>
      {BIO.map((k, i) => {
        const u = easeOut((t - EV.count[i]) / EV.count_dur);
        const rowIn = easeOut((t - (EV.bio + 0.1 + i * 0.12)) / 0.4);
        const done = u >= 0.995;
        return (
          <div key={i} style={{position: 'absolute', left: 44, right: 44, top: 118 + i * 96, height: 84, borderBottom: '2px solid #F3F4F6', display: 'flex', alignItems: 'center', justifyContent: 'space-between', opacity: rowIn}}>
            <span style={{fontSize: 33, fontWeight: 600, color: '#374151'}}>{k.n}</span>
            <span style={{display: 'flex', alignItems: 'center', gap: 16}}>
              <span style={{fontSize: 46, fontWeight: 800, color: INK, fontVariantNumeric: 'tabular-nums', minWidth: 112, textAlign: 'right'}}>{(k.v * u).toFixed(1)}</span>
              <span style={{opacity: done ? 1 : 0, transform: `scale(${done ? 1 : 0.7})`, minWidth: 150, display: 'flex', justifyContent: 'flex-start'}}><Pill bg={k.bg} fg={k.fg} size={25}>{k.s}</Pill></span>
            </span>
          </div>
        );
      })}
      <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 100, clipPath: `inset(0 ${(1 - easeIO(w)) * 100}% 0 0)`, background: 'linear-gradient(90deg,#059669,#34D399 70%,#A7F3D0)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 44px', color: '#fff', fontSize: 37, fontWeight: 800}}>
        <span>Hidden triggers found <span style={{opacity: 0.6, margin: '0 10px'}}>|</span></span><span style={{transform: `scale(${t >= EV.total + 0.3 ? 0.9 + 0.1 * pop : 0.9})`, fontSize: 46, fontVariantNumeric: 'tabular-nums'}}>3 / 3</span>
      </div>
    </div>
  );
};

const SleepPieces: React.FC<{t: number; fps: number}> = ({t, fps}) => {
  const pill = spring({frame: (t - EV.consult) * fps, fps, config: {damping: 14, stiffness: 160, mass: 0.7}});
  const fan = spring({frame: (t - EV.fan) * fps, fps, config: {damping: 12, stiffness: 120, mass: 0.9}});
  const cx = 540, cy = 950;
  const lerpPos = (tx: number) => ({x: lerp(cx, tx, fan), y: lerp(cy - 120, cy + 10, fan)});
  const L1 = lerpPos(290), R1 = lerpPos(790);
  const W = 430, H = 470;
  const o = clamp01(fan * 2);
  return (
    <>
      <div style={{position: 'absolute', left: L1.x - W / 2, top: L1.y - H / 2, width: W, height: H, borderRadius: 34, background: 'linear-gradient(160deg,#065F46,#064E3B)', transform: `rotate(${-3 * fan}deg) scale(${0.55 + 0.45 * fan})`, opacity: o,
        boxShadow: '0 30px 70px rgba(6,78,59,0.35)', fontFamily: FONTS['Inter'], padding: 34, boxSizing: 'border-box'}}>
        <div style={{display: 'inline-block', padding: '6px 20px', borderRadius: 14, background: 'rgba(255,255,255,0.16)', color: '#A7F3D0', fontSize: 26, fontWeight: 800}}>Plan</div>
        <div style={{marginTop: 50, color: '#fff', fontSize: 56, fontWeight: 800, lineHeight: 1.08}}>Deep Sleep Reset</div>
        <div style={{position: 'absolute', left: 34, right: 34, bottom: 40, display: 'flex', flexDirection: 'column', gap: 14}}>
          {[1, 0.78, 0.56].map((wd, i) => <div key={i} style={{width: `${wd * 100 * fan}%`, height: 16, borderRadius: 8, background: i === 0 ? '#34D399' : 'rgba(167,243,208,0.4)'}} />)}
        </div>
      </div>
      <div style={{position: 'absolute', left: R1.x - W / 2, top: R1.y - H / 2, width: W, height: H, borderRadius: 34, background: '#fff', transform: `rotate(${3 * fan}deg) scale(${0.55 + 0.45 * fan})`, opacity: o, overflow: 'hidden',
        boxShadow: '0 30px 70px rgba(17,24,39,0.18)', fontFamily: FONTS['Inter']}}>
        <div style={{position: 'absolute', left: 24, top: 20, padding: '6px 20px', borderRadius: 14, background: '#ECFDF5', color: '#047857', fontSize: 26, fontWeight: 800, zIndex: 2}}>Guide</div>
        <div style={{marginTop: 76, background: INK, color: '#fff', padding: '22px 28px', fontSize: 34, fontWeight: 800, lineHeight: 1.12}}>Evening Recovery Routine</div>
        <div style={{padding: '24px 28px', display: 'flex', flexDirection: 'column', gap: 14}}>
          <SkeletonBlock width="100%" height={15} radius={8} /><SkeletonBlock width="86%" height={15} radius={8} /><SkeletonBlock width="64%" height={15} radius={8} />
          <div style={{marginTop: 14, alignSelf: 'flex-start', padding: '14px 32px', borderRadius: 18, background: GRAD, color: '#fff', fontSize: 29, fontWeight: 800}}>Start tonight</div>
        </div>
      </div>
      <div style={{position: 'absolute', left: 540 - 190, top: 700, width: 380, height: 92, borderRadius: 46, background: '#fff', boxShadow: '0 18px 44px rgba(17,24,39,0.16), 0 0 0 2px #D1FAE5', transform: `scale(${t >= EV.consult ? pill : 0})`,
        display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 16, fontSize: 40, fontWeight: 800, color: INK, fontFamily: FONTS['Inter'], zIndex: 5}}>
        <Logo w={112} /> one consult
      </div>
    </>
  );
};

const BULLETS = ['Baseline organ markers logged', 'Early risk flags ruled out', 'Next routine check in 12 months'];
const AnnualCard: React.FC<{t: number; fps: number}> = ({t, fps}) => {
  const {style} = slideUp(t, EV.annual, fps);
  const pop = spring({frame: (t - EV.doctor) * fps, fps, config: {damping: 9, stiffness: 210, mass: 0.6}});
  const fade = 1 - clamp01((t - (EV.finale - 0.2)) / 0.4);
  return (
    <div style={{...CARD, ...style, opacity: (style.opacity as number) * fade}}>
      <div style={{padding: '36px 44px 0', display: 'flex', alignItems: 'center', gap: 16}}>
        <Ico id="check" size={40} color={EMER} />
        <span style={{fontSize: 37, fontWeight: 800, color: INK}}>Annual Checkup · Summary</span>
      </div>
      <div style={{margin: '24px 44px 0', height: 2, background: '#F3F4F6'}} />
      {BULLETS.map((n, i) => {
        const u = easeOut((t - EV.bullets[i]) / 0.4);
        return (
          <div key={i} style={{position: 'absolute', left: 44, top: 138 + i * 86, display: 'flex', alignItems: 'center', gap: 22, fontSize: 35, fontWeight: 600, color: '#1F2937', opacity: u, transform: `translateY(${(1 - u) * 16}px)`, filter: `blur(${(1 - u) * 5}px)`}}>
            <div style={{width: 16, height: 16, borderRadius: 16, background: EMER}} />{n}
          </div>
        );
      })}
      <div style={{position: 'absolute', right: 40, bottom: 34, padding: '14px 34px', borderRadius: 32, background: GRAD, color: '#fff', fontSize: 33, fontWeight: 800, transform: `scale(${t >= EV.doctor ? pop : 0})`, transformOrigin: 'right bottom', boxShadow: '0 12px 28px rgba(16,185,129,0.45)'}}>
        Doctor reviewed ✓
      </div>
    </div>
  );
};

// ---------- one row group (badge, tiles, labels, card) ----------
const RowGroup: React.FC<{r: number; t: number; fps: number}> = ({r, t, fps}) => {
  const row = ROWS[r];
  const o = outT(r);
  if (t < row.in - 0.02 && r > 0) return null;
  if (t >= EV.finale && r < 5) return null;
  if (r === 0 && t < EV.collapse) return null;
  const inU = r === 0 ? 1 : clamp01((t - row.in) / 0.55);
  const exitU = clamp01((t - o) / 0.42);
  const off = (r === 0 ? 0 : (1 - easeOut(inU)) * 900) - 1100 * easeIn(exitU);
  const blur = (r === 0 ? 0 : 12 * Math.pow(1 - inU, 2)) + 14 * exitU * exitU;
  if (exitU >= 1) return null;
  const badgeU = easeOut((t - (r === 0 ? row.in + 0.05 : row.in + 0.1)) / 0.45);
  const wBadge = 40 + row.cmd.length * 28 + 56;
  const poses = row.apps.map((_, c) => poseOf(r, c, t, fps));
  const inShelf = t >= row.in;
  return (
    <AbsoluteFill style={{transform: `translateY(${off}px)`, filter: blur > 0.1 ? `blur(${blur}px)` : undefined, opacity: 1 - clamp01((exitU - 0.55) / 0.45)}}>
      {inShelf ? (
        <div style={{position: 'absolute', left: 540 - wBadge / 2, top: L.badge_y - 34, width: wBadge, height: 68, borderRadius: 24, background: GRAD, color: '#fff', fontSize: 44, fontWeight: 800,
          display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: badgeU, transform: `scale(${0.85 + 0.15 * badgeU})`, boxShadow: '0 14px 34px rgba(16,185,129,0.35)', fontFamily: FONTS['Inter']}}>
          {row.cmd}
          <Brackets w={wBadge} h={68} pad={lerp(40, 16, badgeU)} op={badgeU} />
        </div>
      ) : null}
      {t < EV.finale ? row.apps.map((app, c) => <Tile key={app.id} app={app} p={poses[c]} />) : null}
      {inShelf ? row.apps.map((app, c) => (
        <React.Fragment key={app.id}>
          <div style={{position: 'absolute', left: heroPos(c).x - 100, width: 200, top: heroPos(c).y + C.layout.names_dy - 22, textAlign: 'center', fontSize: 22, fontWeight: 700, color: '#065F46', opacity: poses[c].label, whiteSpace: 'nowrap', fontFamily: FONTS['Inter']}}>
            {app.name}
          </div>
          <Sparkles x={heroPos(c).x} y={heroPos(c).y} size={C.hero.tile} t0={row.acts[c]} t={t} seed={app.id} />
        </React.Fragment>
      )) : null}
      {r === 0 ? <><LabCard t={t} fps={fps} /><Teaser t={t} fps={fps} /></> : null}
      {r === 1 ? <HeartCard t={t} fps={fps} /> : null}
      {r === 2 ? <GutCard t={t} fps={fps} /> : null}
      {r === 3 ? <BioCard t={t} fps={fps} /> : null}
      {r === 4 ? <SleepPieces t={t} fps={fps} /> : null}
      {r === 5 ? <AnnualCard t={t} fps={fps} /> : null}
    </AbsoluteFill>
  );
};

const SpeedLines: React.FC<{t: number}> = ({t}) => (
  <>
    {ROWS.slice(0, 5).map((_, r) => {
      const u = (t - outT(r) + 0.02) / 0.62;
      if (u < 0 || u > 1) return null;
      return Array.from({length: 10}).map((__, k) => {
        const len = 300 + 380 * random(`sl${r}${k}`);
        const x = 40 + 1000 * random(`sx${r}${k}`);
        const y = lerp(1500, -len, easeOut(u) * 0.9 + 0.1 * u) + 300 * random(`sy${r}${k}`);
        return <div key={`${r}-${k}`} style={{position: 'absolute', left: x, top: y, width: 2, height: len, borderRadius: 2, background: `linear-gradient(to top, rgba(52,211,153,0), rgba(52,211,153,0.85))`, opacity: Math.sin(Math.PI * u)}} />;
      });
    })}
  </>
);

const WORD = 'CHECK';
const Finale: React.FC<{t: number; fps: number; part: 'back' | 'front'}> = ({t, fps, part}) => {
  if (t < EV.finale + 0.4 && part === 'front') return null;
  if (t < EV.finale && part === 'back') return null;
  const g = C.final;
  const pitch = g.cell + g.gap;
  const gw = 5 * g.cell + 4 * g.gap, gh = 6 * g.cell + 5 * g.gap;
  const left = g.cx - gw / 2, top = g.cy - gh / 2;
  const fl = (t - EV.flash) / 0.7;
  const flash = fl > 0 && fl < 1 ? Math.sin(Math.PI * fl) : 0;
  const sw = easeIO((t - EV.sweep) / 0.55);
  const rowY = g.cy + (3 - 2.5) * pitch - g.cell / 2 - 14;
  const lock = spring({frame: (t - EV.sweep - 0.5) * fps, fps, config: {damping: 12, stiffness: 160, mass: 0.7}});
  const pillK = spring({frame: (t - EV.pill) * fps, fps, config: {damping: 17, stiffness: 120, mass: 0.9}});
  const typed = EV.type.filter((x: number) => t >= x).length;
  const post = clamp01((t - EV.post) / 0.25);
  const cursorOn = t >= EV.type[0] - 0.2 ? Math.floor(t * 2.2) % 2 === 0 : false;
  if (part === 'back') return (
    <>
      {sw > 0 ? <div style={{position: 'absolute', left: left - 16, top: rowY, width: (gw + 32) * sw, height: g.cell + 28, borderRadius: 24, background: 'linear-gradient(90deg,#059669,#34D399)', boxShadow: '0 0 40px rgba(52,211,153,0.55)', zIndex: 0}} /> : null}
      {sw >= 1 ? <div style={{position: 'absolute', left: left - 16, top: rowY, width: gw + 32, height: g.cell + 28}}><Brackets w={gw + 32} h={g.cell + 28} pad={lerp(34, 14, lock)} len={34} thick={7} color="#047857" op={clamp01(lock)} /></div> : null}
      {flash > 0 ? <div style={{position: 'absolute', left: left - 28, top: top - 28, width: gw + 56, height: gh + 56, borderRadius: 34, border: '5px solid #EF4444', boxShadow: '0 0 44px rgba(239,68,68,0.6), inset 0 0 40px rgba(239,68,68,0.25)', opacity: flash}} /> : null}
    </>
  );
  return (
    <div style={{position: 'absolute', left: 100, width: 880, top: L.pill_top + (1 - pillK) * 260, height: L.pill_h, borderRadius: L.pill_h / 2, background: '#fff', opacity: clamp01((t - EV.pill) * 6), boxShadow: '0 26px 64px rgba(17,24,39,0.16), 0 3px 10px rgba(17,24,39,0.06)',
      display: 'flex', alignItems: 'center', padding: '0 22px', gap: 22, fontFamily: FONTS['Inter']}}>
      <div style={{width: 72, height: 72, borderRadius: 72, background: '#fff', boxShadow: '0 0 0 2px #D1FAE5', display: 'flex', alignItems: 'center', justifyContent: 'center', overflow: 'hidden', flexShrink: 0}}><LogoMark size={72} /></div>
      <div style={{flex: 1, fontSize: 38, fontWeight: typed ? 800 : 500, color: typed ? INK : '#9CA3AF', letterSpacing: typed ? 3 : 0, display: 'flex', alignItems: 'center'}}>
        {typed ? WORD.slice(0, typed) : 'Add a comment...'}
        {t >= EV.type[0] - 0.2 ? <span style={{display: 'inline-block', width: 4, height: 44, marginLeft: 4, background: INK, opacity: cursorOn ? 1 : 0}} /> : null}
      </div>
      <div style={{padding: '14px 38px', borderRadius: 40, fontSize: 34, fontWeight: 800, color: post > 0 ? '#fff' : '#9CA3AF', background: post > 0 ? `rgb(${lerp(229, 59, post)},${lerp(231, 130, post)},${lerp(235, 246, post)})` : '#E5E7EB',
        boxShadow: post > 0 ? `0 0 ${36 * post}px rgba(59,130,246,${0.7 * post})` : undefined}}>Post</div>
    </div>
  );
};

// ---------- scene ----------
export const Health30: React.FC<{end_s?: number; t0?: number}> = ({t0 = 0}) => {
  const frame = useCurrentFrame();
  const {fps, width: vw} = useVideoConfig();
  const k = vw / 1080; // layout numbers are in 1080 x 1920 units; the 4K master just scales them
  const t = frame / fps + t0; // t0 only for montage samples
  const deep = easeIO((t - 26.9) / 0.7) * (1 - easeIO((t - 34.9) / 0.6));
  const breathe = 1 + 0.05 * Math.sin(t * 1.4);
  const count = allActs.filter((x) => t >= x).length;
  const barOp = clamp01((t - 6.7) / 0.4);
  // hook logo
  const aU = spring({frame: t * fps, fps, config: {damping: 11, stiffness: 120, mass: 0.8}});
  const aFade = 1 - easeIO((t - 0.85) / 0.7);
  const ring = (t - EV.burst) / 1.15, ring2 = (t - EV.burst - 0.1) / 1.2;
  const midY = cellPos(2, 0, 'm').y, topY = cellPos(0, 0, 'm').y;
  const band = (() => {
    if (t < EV.hl || t > EV.collapse + 0.6) return null;
    const jump = easeIO((t - EV.hl_jump) / 0.22);
    return {y: lerp(midY, topY, jump), op: clamp01((t - EV.hl) / 0.12) * (1 - clamp01((t - (EV.collapse + 0.15)) / 0.4))};
  })();
  const mw = 5 * C.matrix.cell + 4 * C.matrix.gap;
  return (
    <AbsoluteFill style={{background: '#FFFFFF', overflow: 'hidden'}}>
    <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, transform: `scale(${k})`, transformOrigin: '0 0', fontFamily: FONTS['Inter'], overflow: 'hidden'}}>
      <AbsoluteFill style={{backgroundImage: 'radial-gradient(circle, rgba(229,231,235,0.15) 0%, rgba(209,213,219,0.45) 1.7px, transparent 2.3px)', backgroundSize: '36px 36px', backgroundPosition: '18px 18px'}} />
      <div style={{position: 'absolute', left: 540 - 760, top: 880 - 760, width: 1520, height: 1520, borderRadius: 1520, transform: `scale(${breathe})`,
        background: 'radial-gradient(circle, rgba(110,231,183,0.18) 0%, rgba(110,231,183,0.09) 38%, rgba(110,231,183,0) 68%)'}} />
      <div style={{position: 'absolute', left: 540 - 760, top: 880 - 760, width: 1520, height: 1520, borderRadius: 1520, transform: `scale(${breathe * 1.03})`, opacity: deep,
        background: 'radial-gradient(circle, rgba(52,211,153,0.30) 0%, rgba(52,211,153,0.14) 40%, rgba(52,211,153,0) 70%)'}} />
      {/* hook: shockwave + logo */}
      {ring > 0 && ring < 1 ? <div style={{position: 'absolute', left: 540 - 900 * easeOut(ring), top: 960 - 900 * easeOut(ring), width: 1800 * easeOut(ring), height: 1800 * easeOut(ring), borderRadius: 2000, border: `${7 * (1 - ring) + 1}px solid rgba(52,211,153,${0.9 * (1 - ring)})`, boxShadow: `0 0 50px rgba(110,231,183,${0.5 * (1 - ring)})`}} /> : null}
      {ring2 > 0 && ring2 < 1 ? <div style={{position: 'absolute', left: 540 - 760 * easeOut(ring2), top: 960 - 760 * easeOut(ring2), width: 1520 * easeOut(ring2), height: 1520 * easeOut(ring2), borderRadius: 2000, border: `3px solid rgba(110,231,183,${0.7 * (1 - ring2)})`}} /> : null}
      {aFade > 0.003 ? (
        <div style={{position: 'absolute', left: 540 - 270, top: 960 - 90, width: 540, opacity: aFade, transform: `scale(${aU * (1 + 0.06 * Math.sin(t * 5) + 0.1 * clamp01((t - 0.7) / 0.2)) * (0.6 + 0.4 * aFade)}) rotate(${Math.sin(t * 2.4) * 4}deg)`}}>
          <Logo w={540} />
        </div>
      ) : null}
      {band ? <div style={{position: 'absolute', left: 540 - mw / 2 - 22, top: band.y - C.matrix.cell / 2 - 16, width: mw + 44, height: C.matrix.cell + 32, borderRadius: 26, background: 'rgba(52,211,153,0.26)', border: '2.5px solid rgba(16,185,129,0.55)', boxShadow: '0 0 36px rgba(52,211,153,0.35)', opacity: band.op}} /> : null}
      {ROWS.flatMap((row, r) => (t < EV.collapse || (r > 0 && t < EV.collapse + 1.0)) && t < row.in ? row.apps.map((app, c) => <Tile key={app.id} app={app} p={poseOf(r, c, t, fps)} />) : [])}
      {ROWS.map((_, r) => <RowGroup key={r} r={r} t={t} fps={fps} />)}
      <Finale t={t} fps={fps} part="back" />
      {t >= EV.finale ? ROWS.flatMap((row, r) => row.apps.map((app, c) => <Tile key={`f${app.id}`} app={app} p={poseOf(r, c, t, fps)} />)) : null}
      <Finale t={t} fps={fps} part="front" />
      <SpeedLines t={t} />
      {/* progress bar: 30 micro rounded squares + counter */}
      <div style={{position: 'absolute', left: 110, width: 860, top: L.progress_y - 40, opacity: barOp}}>
        <div style={{display: 'flex', justifyContent: 'flex-end', fontSize: 28, fontWeight: 800, color: '#065F46', fontVariantNumeric: 'tabular-nums', marginBottom: 12}}>{count}/30</div>
        <div style={{display: 'flex', gap: 5}}>
          {Array.from({length: 30}).map((_, q) => {
            const f = q < allActs.length ? easeOut((t - allActs[q]) / 0.3) : 0;
            return <div key={q} style={{flex: 1, height: 24, borderRadius: 7, background: '#E5E7EB', overflow: 'hidden'}}><div style={{width: `${f * 100}%`, height: '100%', background: 'linear-gradient(90deg,#065F46,#10B981,#34D399)'}} /></div>;
          })}
        </div>
      </div>
      {/* header + footer (static) */}
      <div style={{position: 'absolute', left: 0, right: 0, top: L.header_y - 34, height: 68, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 22}}>
        <Logo w={168} />
        <span style={{fontSize: 50, fontWeight: 300, color: '#34D399', transform: 'skewX(-14deg)'}}>/</span>
        <span style={{fontSize: 44, fontWeight: 800, color: '#1F2937', letterSpacing: -0.5}}>Integrity Hospital</span>
      </div>
      <div style={{position: 'absolute', left: 60, width: 960, top: L.footer_y - 38, height: 76, borderRadius: 38, background: 'rgba(255,255,255,0.94)', boxShadow: '0 12px 34px rgba(17,24,39,0.10), 0 0 0 1.5px #E5E7EB', display: 'flex', alignItems: 'center'}}>
        {[['instagram', '#E1306C', '@integrityhospital'], ['youtube', '#FF0000', 'Integrity Hospital'], ['facebook', '#1877F2', '/integrityhospital']].map(([ic, col, label], i) => (
          <div key={ic} style={{flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 10, fontSize: 23, fontWeight: 700, color: '#374151', borderLeft: i ? '2px solid #E5E7EB' : undefined, whiteSpace: 'nowrap'}}>
            <Ico id={ic} size={30} color={col} />{label}
          </div>
        ))}
      </div>
    </div>
    </AbsoluteFill>
  );
};
