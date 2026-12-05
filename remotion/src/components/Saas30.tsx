// ITCODLAB /ai explainer: 30 SaaS app tiles, 6 slash commands (Faiz brief, 54 s, 9:16). Pure Remotion 2D/2.5D UI (no stills, no zoom tricks).
// Every number (times, grid, sizes) comes from saas30/saas30.json, the SAME file scripts/tiles_check.py reads. Deterministic per frame.
import React from 'react';
import {AbsoluteFill, Img, interpolate, random, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Caret} from '../ext/remocn/caret';
import {SkeletonBlock} from '../ext/remocn/skeleton-block';
import {FONTS} from '../ext/fonts';
import C from './saas30/saas30.json';

type App = {id: string; name: string; file: string; color: string; bleed: boolean};
type Row = {id: string; cmd: string; in: number; acts: number[]; apps: App[]};
const ROWS = C.rows as Row[];
const EV = C.ev as any;
const L = C.layout;
const CORAL = '#D97757';
const EMER = '#10B981';
const MINT = '#6EE7B7';
const INK = '#111827';

const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
const easeOut = (x: number) => 1 - Math.pow(1 - clamp01(x), 3);
const easeIn = (x: number) => Math.pow(clamp01(x), 3);
const easeIO = (x: number) => { const k = clamp01(x); return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; };
const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
const SPR = {damping: 14, stiffness: 150, mass: 0.8};
const outT = (r: number) => (r < ROWS.length - 1 ? ROWS[r + 1].in - 0.1 : 1e9);
export const allActs = ROWS.flatMap((r) => r.acts);

// ---------- geometry (also used by tiles_check.py through the same json) ----------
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
const Asterisk: React.FC<{size: number; rot?: number; color?: string}> = ({size, rot = 0, color = CORAL}) => {
  const lens = [1, 0.78, 0.96, 0.86, 0.72, 1, 0.84, 0.97, 0.76, 0.92, 0.7, 0.88];
  return (
    <svg width={size} height={size} viewBox="-50 -50 100 100" style={{transform: `rotate(${rot}deg)`, overflow: 'visible'}}>
      {lens.map((l, i) => (
        <rect key={i} x={-4.2} y={-46 * l} width={8.4} height={46 * l - 6} rx={4.2} fill={color} transform={`rotate(${i * 30})`} />
      ))}
      <circle r={9} fill={color} />
    </svg>
  );
};

const Brackets: React.FC<{w: number; h: number; pad: number; len?: number; thick?: number; color?: string; op?: number}> = ({w, h, pad, len = 24, thick = 5, color = EMER, op = 1}) => {
  const base: React.CSSProperties = {position: 'absolute', width: len, height: len, borderStyle: 'solid', borderColor: color, borderWidth: 0};
  return (
    <div style={{position: 'absolute', left: -pad, top: -pad, width: w + pad * 2, height: h + pad * 2, opacity: op, pointerEvents: 'none'}}>
      <div style={{...base, left: 0, top: 0, borderLeftWidth: thick, borderTopWidth: thick, borderTopLeftRadius: 8}} />
      <div style={{...base, right: 0, top: 0, borderRightWidth: thick, borderTopWidth: thick, borderTopRightRadius: 8}} />
      <div style={{...base, left: 0, bottom: 0, borderLeftWidth: thick, borderBottomWidth: thick, borderBottomLeftRadius: 8}} />
      <div style={{...base, right: 0, bottom: 0, borderRightWidth: thick, borderBottomWidth: thick, borderBottomRightRadius: 8}} />
    </div>
  );
};

const LogoImg: React.FC<{app: App; size: number; gray: number}> = ({app, size, gray}) => (
  <Img src={staticFile(`assets/logos/${app.file}`)}
    style={{width: size * 0.56, height: size * 0.56, objectFit: 'contain', borderRadius: app.bleed ? size * 0.14 : 0, filter: `grayscale(${gray})`, opacity: 1 - 0.38 * gray}} />
);

type Pose = {x: number; y: number; size: number; rot: number; blur: number; gray: number; op: number; glow: number; pop: number; label: number};

const Tile: React.FC<{app: App; p: Pose}> = ({app, p}) => {
  if (p.op <= 0.003 || p.size < 2) return null;
  const s = p.size;
  return (
    <div style={{position: 'absolute', left: p.x - s / 2, top: p.y - s / 2, width: s, height: s, borderRadius: s * 0.24, background: '#fff',
      boxShadow: `0 ${s * 0.12}px ${s * 0.3}px rgba(17,24,39,0.10), 0 2px 6px rgba(17,24,39,0.06)` + (p.glow > 0 ? `, 0 0 0 ${3.5 * p.glow}px ${MINT}, 0 0 ${38 * p.glow}px rgba(52,211,153,${0.65 * p.glow})` : ''),
      transform: `rotate(${p.rot}deg) scale(${p.pop})`, opacity: p.op, filter: p.blur > 0.05 ? `blur(${p.blur}px)` : undefined,
      display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
      <LogoImg app={app} size={s} gray={p.gray} />
    </div>
  );
};

const Sparkles: React.FC<{x: number; y: number; size: number; t0: number; t: number; seed: string}> = ({x, y, size, t0, t, seed}) => {
  const u = (t - t0) / 0.75;
  if (u < 0 || u > 1) return null;
  const cols = ['#34D399', '#6EE7B7', '#065F46', '#A7F3D0', '#10B981'];
  return (
    <>
      {Array.from({length: 18}).map((_, k) => {
        const a = (k / 18) * Math.PI * 2 + random(`${seed}a${k}`) * 0.3;
        const d = size * 0.5 + (22 + 60 * random(`${seed}d${k}`)) * easeOut(u);
        const sz = (6 + 6 * random(`${seed}s${k}`)) * (1 - u * 0.8);
        return (
          <div key={k} style={{position: 'absolute', left: x + Math.cos(a) * d * 1.0 - sz / 2, top: y + Math.sin(a) * d + 18 * u * u - sz / 2, width: sz, height: sz, background: cols[k % cols.length],
            borderRadius: 2, opacity: 1 - u * u, transform: `rotate(${45 + u * 90}deg)`}} />
        );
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
const CARD: React.CSSProperties = {position: 'absolute', left: 90, width: 900, top: L.card_top, height: L.card_h, background: '#fff', borderRadius: 38,
  boxShadow: '0 30px 70px rgba(17,24,39,0.13), 0 4px 12px rgba(17,24,39,0.06)', fontFamily: FONTS['Inter']};
const Dot: React.FC<{c: string; s?: number}> = ({c, s = 24}) => <div style={{width: s, height: s, borderRadius: s, background: c, boxShadow: `0 0 0 6px ${c}22`}} />;

const DeployCard: React.FC<{t: number; fps: number}> = ({t, fps}) => {
  const {style} = slideUp(t, EV.deploy, fps);
  const fixed = clamp01((t - EV.fixed) / 0.45);
  const scan = clamp01((t - 12.2) / 1.05);
  const dim = t > EV.teaser[0] ? 1 - 0.7 * clamp01((t - EV.teaser[0]) / 0.2) : 1;
  const red = '#EF4444', green = '#22C55E';
  return (
    <div style={{...CARD, ...style, opacity: (style.opacity as number) * dim, overflow: 'hidden'}}>
      <div style={{padding: '40px 48px 0', display: 'flex', alignItems: 'center', justifyContent: 'space-between'}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 16}}>
          <Img src={staticFile('assets/logos/vercel.svg')} style={{width: 34, height: 34}} />
          <span style={{fontSize: 34, fontWeight: 800, color: INK}}>my-app · production</span>
        </div>
        <span style={{fontSize: 24, fontWeight: 600, color: '#6B7280'}}>deploy #214</span>
      </div>
      <div style={{margin: '26px 48px 0', height: 2, background: '#F3F4F6'}} />
      <div style={{position: 'relative', margin: '34px 48px 0', height: 120, borderRadius: 24, background: fixed > 0.5 ? '#F0FDF4' : '#FEF2F2', padding: '0 30px', display: 'flex', alignItems: 'center', gap: 20}}>
        <Dot c={fixed > 0.5 ? green : red} />
        <div style={{position: 'relative', flex: 1, height: 44}}>
          <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', fontSize: 27, fontWeight: 700, color: '#991B1B', opacity: 1 - fixed, filter: `blur(${fixed * 6}px)`, whiteSpace: 'nowrap'}}>
            {'Build failed — TypeError: cannot read \'user\''}
          </div>
          <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', fontSize: 27, fontWeight: 700, color: '#166534', opacity: fixed, filter: `blur(${(1 - fixed) * 6}px)`, whiteSpace: 'nowrap'}}>
            {'Live — my-app.vercel.app · 0 errors'}
          </div>
        </div>
        <div style={{width: 54, height: 54, display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: 1 - fixed}}>
          <Asterisk size={50} rot={t * 360} />
        </div>
        <div style={{position: 'absolute', right: 30, width: 54, height: 54, opacity: fixed, display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${0.6 + 0.4 * easeOut(fixed)})`}}>
          <svg width="54" height="54" viewBox="0 0 54 54"><circle cx="27" cy="27" r="25" fill={green} /><path d="M15 28l9 9 16-18" stroke="#fff" strokeWidth="6" fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>
        </div>
      </div>
      <div style={{display: 'flex', gap: 14, margin: '30px 48px 0'}}>
        {['Build 38s', 'Region iad1', 'Commit a3f9c1'].map((x) => (
          <div key={x} style={{padding: '10px 22px', borderRadius: 16, background: '#F3F4F6', fontSize: 24, fontWeight: 600, color: '#4B5563'}}>{x}</div>
        ))}
      </div>
      {scan > 0 && scan < 1 ? (
        <div style={{position: 'absolute', left: 0, right: 0, top: 150 + scan * 260, height: 4, background: `linear-gradient(90deg, transparent, ${CORAL}, transparent)`, boxShadow: `0 0 26px 8px rgba(217,119,87,0.55)`, opacity: Math.sin(Math.PI * scan)}} />
      ) : null}
    </div>
  );
};

const Teaser: React.FC<{t: number; fps: number}> = ({t, fps}) => {
  const [a, b] = EV.teaser;
  if (t < a || t > b + 0.1) return null;
  const k = spring({frame: (t - a) * fps, fps, config: {damping: 13, stiffness: 190, mass: 0.7}});
  const out = clamp01((t - (b - 0.12)) / 0.2);
  const ics = ['stripe', 'paypal', 'square', 'quickbooks', 'xero'];
  return (
    <div style={{position: 'absolute', left: 150, width: 780, top: 800, height: 280, borderRadius: 36, background: '#fff', transform: `scale(${(0.7 + 0.3 * k) * (1 - 0.06 * out)})`, opacity: (1 - out) * clamp01((t - a) * 8),
      boxShadow: '0 34px 80px rgba(17,24,39,0.20), 0 0 0 3px #6EE7B7', fontFamily: FONTS['Inter'], display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 22}}>
      <div style={{position: 'relative', padding: '8px 30px', borderRadius: 18, background: 'linear-gradient(100deg,#065F46,#34D399)', color: '#fff', fontSize: 38, fontWeight: 800}}>
        /money
        <Brackets w={150} h={56} pad={12} len={16} thick={4} />
      </div>
      <div style={{display: 'flex', gap: 18, alignItems: 'center'}}>
        {ics.map((x) => (
          <div key={x} style={{width: 84, height: 84, borderRadius: 22, background: '#fff', boxShadow: '0 8px 20px rgba(17,24,39,0.12)', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
            <Img src={staticFile(`assets/logos/${x}.svg`)} style={{width: 48, height: 48}} />
          </div>
        ))}
        <svg width="64" height="84" viewBox="0 0 64 84" style={{transform: `translateY(${Math.sin((t - a) * 14) * 4}px)`}}>
          <path d="M32 8v56M12 46l20 22 20-22" stroke="#22C55E" strokeWidth="9" fill="none" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </div>
    </div>
  );
};

const EMAIL_TXT = "Hi Sam, thanks for the quick note. Yes, Thursday works, I'll...";
const EmailCard: React.FC<{t: number; fps: number}> = ({t, fps}) => {
  const {style} = slideUp(t, EV.email, fps);
  const [t0, t1] = EV.typing;
  const n = Math.floor(EMAIL_TXT.length * clamp01((t - t0) / (t1 - t0)));
  const pill = spring({frame: (t - EV.draft) * fps, fps, config: {damping: 10, stiffness: 220, mass: 0.6}});
  return (
    <div style={{...CARD, ...style}}>
      <div style={{padding: '38px 48px 0', display: 'flex', alignItems: 'center', justifyContent: 'space-between'}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 16}}>
          <Img src={staticFile('assets/logos/gmail.svg')} style={{width: 46, height: 46}} />
          <span style={{fontSize: 30, fontWeight: 700, color: '#6B7280'}}>New message</span>
        </div>
        <div style={{padding: '8px 26px', borderRadius: 20, background: '#DCFCE7', color: '#15803D', fontSize: 28, fontWeight: 800, transform: `scale(${t >= EV.draft ? pill : 0})`, boxShadow: '0 6px 16px rgba(34,197,94,0.3)'}}>Draft</div>
      </div>
      <div style={{margin: '24px 48px 0', borderTop: '2px solid #F3F4F6', padding: '20px 0', display: 'flex', gap: 14, fontSize: 32, color: INK, fontWeight: 800, alignItems: 'center'}}>
        <span style={{color: '#9CA3AF', fontWeight: 600}}>Subject</span> Re: Files for Thursday
      </div>
      <div style={{margin: '0 48px', borderTop: '2px solid #F3F4F6', padding: '22px 0', height: 150, fontSize: 35, lineHeight: 1.4, fontWeight: 500, color: '#1F2937'}}>
        {EMAIL_TXT.slice(0, n)}
        <Caret color={EMER} width={4} height={38} radius={2} blink={n >= EMAIL_TXT.length || n === 0} blinkPerSecond={2} marginLeft={3} style={{verticalAlign: 'text-bottom'}} />
      </div>
      <div style={{position: 'absolute', right: 48, bottom: 34, display: 'flex', alignItems: 'center', gap: 12, fontSize: 28, fontWeight: 700, color: '#6B7280'}}>
        <Asterisk size={34} /> written by Claude
      </div>
    </div>
  );
};

const TASKS = [{t: 'Landing page copy', d: '(Due Fri)', od: true}, {t: 'Client invoice', d: '', od: false}, {t: 'Launch video edit', d: '(Due Mon)', od: false}];
const TaskCard: React.FC<{t: number; fps: number}> = ({t, fps}) => {
  const {style} = slideUp(t, EV.tasks, fps);
  const flag = spring({frame: (t - EV.overdue) * fps, fps, config: {damping: 9, stiffness: 200, mass: 0.6}});
  return (
    <div style={{...CARD, ...style}}>
      <div style={{padding: '38px 48px 0', fontSize: 36, fontWeight: 800, color: INK, display: 'flex', justifyContent: 'space-between'}}>
        <span>This week</span><span style={{fontSize: 26, color: '#6B7280', fontWeight: 600}}>3 open</span>
      </div>
      {TASKS.map((k, i) => {
        const u = easeOut((t - (EV.tasks + 0.15 + i * 0.14)) / 0.4);
        const hot = k.od && t >= EV.overdue;
        return (
          <div key={i} style={{position: 'absolute', left: 36, right: 36, top: 118 + i * 100, height: 84, borderRadius: 22, background: hot ? '#FEF2F2' : '#F9FAFB', opacity: u, transform: `translateX(${(1 - u) * 60}px) ${hot ? `translateX(${Math.sin((t - EV.overdue) * 50) * 5 * (1 - clamp01((t - EV.overdue) / 0.5))}px)` : ''}`,
            display: 'flex', alignItems: 'center', padding: '0 28px', gap: 22, boxShadow: hot ? 'inset 8px 0 0 #EF4444' : undefined}}>
            <div style={{width: 36, height: 36, borderRadius: 10, border: `4px solid ${hot ? '#EF4444' : '#D1D5DB'}`, background: '#fff'}} />
            <div style={{fontSize: 33, fontWeight: 700, color: INK, flex: 1, whiteSpace: 'nowrap'}}>{k.t} <span style={{color: hot ? '#DC2626' : '#9CA3AF', fontWeight: 600}}>{k.d}</span></div>
            {hot ? <div style={{padding: '6px 20px', borderRadius: 16, background: '#EF4444', color: '#fff', fontSize: 24, fontWeight: 800, transform: `scale(${flag})`}}>Overdue</div> : null}
          </div>
        );
      })}
    </div>
  );
};

const LEDGER = [{n: 'Northwind Studio', v: 2760}, {n: 'Lena Park', v: 1240}, {n: 'Acme Co', v: 820}];
const money = (v: number) => '$' + Math.round(v).toLocaleString('en-US');
const LedgerCard: React.FC<{t: number; fps: number}> = ({t, fps}) => {
  const {style} = slideUp(t, EV.ledger, fps);
  const w = clamp01((t - EV.total) / 0.55);
  const pop = spring({frame: (t - EV.total - 0.3) * fps, fps, config: {damping: 11, stiffness: 190, mass: 0.6}});
  return (
    <div style={{...CARD, ...style, overflow: 'hidden'}}>
      <div style={{padding: '38px 48px 0', fontSize: 40, fontWeight: 800, color: INK}}>Who still owes you</div>
      {LEDGER.map((k, i) => {
        const u = easeOut((t - EV.count[i]) / EV.count_dur);
        const rowIn = easeOut((t - (EV.ledger + 0.1 + i * 0.12)) / 0.4);
        return (
          <div key={i} style={{position: 'absolute', left: 48, right: 48, top: 118 + i * 82, height: 70, borderBottom: '2px solid #F3F4F6', display: 'flex', alignItems: 'center', justifyContent: 'space-between', opacity: rowIn}}>
            <span style={{fontSize: 34, fontWeight: 600, color: '#374151'}}>{k.n}</span>
            <span style={{fontSize: 40, fontWeight: 800, color: INK, fontVariantNumeric: 'tabular-nums'}}>{money(k.v * u)}</span>
          </div>
        );
      })}
      <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 96, clipPath: `inset(0 ${(1 - easeIO(w)) * 100}% 0 0)`, background: 'linear-gradient(90deg,#059669,#34D399 70%,#A7F3D0)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 48px', color: '#fff', fontSize: 38, fontWeight: 800}}>
        <span>Total owed</span><span style={{transform: `scale(${t >= EV.total + 0.3 ? 0.9 + 0.1 * pop : 0.9})`, fontSize: 46, fontVariantNumeric: 'tabular-nums'}}>$4,820</span>
      </div>
    </div>
  );
};

const ChatPieces: React.FC<{t: number; fps: number}> = ({t, fps}) => {
  const pill = spring({frame: (t - EV.onechat) * fps, fps, config: {damping: 14, stiffness: 160, mass: 0.7}});
  const fan = spring({frame: (t - EV.fan) * fps, fps, config: {damping: 12, stiffness: 120, mass: 0.9}});
  const cx = 540, cy = 930;
  const lerpPos = (tx: number) => ({x: lerp(cx, tx, fan), y: lerp(cy - 120, cy + 30, fan)});
  const L1 = lerpPos(290), R1 = lerpPos(790);
  const W = 430, H = 470;
  const o = clamp01(fan * 2);
  return (
    <>
      <div style={{position: 'absolute', left: L1.x - W / 2, top: L1.y - H / 2, width: W, height: H, borderRadius: 34, background: 'linear-gradient(160deg,#065F46,#064E3B)', transform: `rotate(${-3 * fan}deg) scale(${0.55 + 0.45 * fan})`, opacity: o,
        boxShadow: '0 30px 70px rgba(6,78,59,0.35)', fontFamily: FONTS['Inter'], padding: 34, boxSizing: 'border-box'}}>
        <div style={{display: 'inline-block', padding: '6px 20px', borderRadius: 14, background: 'rgba(255,255,255,0.16)', color: '#A7F3D0', fontSize: 26, fontWeight: 800}}>Deck</div>
        <div style={{marginTop: 60, color: '#fff', fontSize: 56, fontWeight: 800, lineHeight: 1.08}}>Q4 Launch Plan</div>
        <div style={{position: 'absolute', left: 34, right: 34, bottom: 38, display: 'flex', gap: 14, alignItems: 'flex-end', height: 90}}>
          {[0.4, 0.65, 0.5, 0.9].map((h, i) => <div key={i} style={{flex: 1, height: 90 * h * fan, borderRadius: 10, background: i === 3 ? '#34D399' : 'rgba(167,243,208,0.45)'}} />)}
        </div>
      </div>
      <div style={{position: 'absolute', left: R1.x - W / 2, top: R1.y - H / 2, width: W, height: H, borderRadius: 34, background: '#fff', transform: `rotate(${3 * fan}deg) scale(${0.55 + 0.45 * fan})`, opacity: o, overflow: 'hidden',
        boxShadow: '0 30px 70px rgba(17,24,39,0.18)', fontFamily: FONTS['Inter']}}>
        <div style={{position: 'absolute', left: 24, top: 22, padding: '6px 20px', borderRadius: 14, background: '#ECFDF5', color: '#047857', fontSize: 26, fontWeight: 800, zIndex: 2}}>Email</div>
        <div style={{marginTop: 78, background: INK, color: '#fff', padding: '26px 30px', fontSize: 38, fontWeight: 800, lineHeight: 1.1}}>New drop is live</div>
        <div style={{padding: '28px 30px', display: 'flex', flexDirection: 'column', gap: 16}}>
          <SkeletonBlock width="100%" height={16} radius={8} /><SkeletonBlock width="86%" height={16} radius={8} /><SkeletonBlock width="64%" height={16} radius={8} />
          <div style={{marginTop: 14, alignSelf: 'flex-start', padding: '14px 34px', borderRadius: 18, background: 'linear-gradient(100deg,#059669,#34D399)', color: '#fff', fontSize: 30, fontWeight: 800}}>Shop now</div>
        </div>
      </div>
      <div style={{position: 'absolute', left: 540 - 175, top: 700, width: 350, height: 92, borderRadius: 46, background: '#fff', boxShadow: '0 18px 44px rgba(17,24,39,0.16), 0 0 0 2px #D1FAE5', transform: `scale(${t >= EV.onechat ? pill : 0})`,
        display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 16, fontSize: 40, fontWeight: 800, color: INK, fontFamily: FONTS['Inter'], zIndex: 5}}>
        <Asterisk size={46} rot={t * 40} /> one chat
      </div>
    </>
  );
};

const NOTES = ['Ship the pricing page by Friday', 'Sam sends the new logo files', 'Book the next call for Tuesday'];
const NotesCard: React.FC<{t: number; fps: number}> = ({t, fps}) => {
  const {style} = slideUp(t, EV.notes, fps);
  const pop = spring({frame: (t - EV.followup) * fps, fps, config: {damping: 9, stiffness: 210, mass: 0.6}});
  const fade = 1 - clamp01((t - (EV.finale - 0.2)) / 0.4);
  return (
    <div style={{...CARD, ...style, opacity: (style.opacity as number) * fade}}>
      <div style={{padding: '38px 48px 0', display: 'flex', alignItems: 'center', gap: 18}}>
        <Img src={staticFile('assets/logos/fireflies.svg')} style={{width: 44, height: 44}} />
        <span style={{fontSize: 36, fontWeight: 800, color: INK}}>Call notes · Client sync</span>
      </div>
      {NOTES.map((n, i) => {
        const u = easeOut((t - EV.bullets[i]) / 0.4);
        return (
          <div key={i} style={{position: 'absolute', left: 48, top: 116 + i * 82, display: 'flex', alignItems: 'center', gap: 20, fontSize: 34, fontWeight: 600, color: '#1F2937', opacity: u, transform: `translateY(${(1 - u) * 16}px)`, filter: `blur(${(1 - u) * 5}px)`}}>
            <div style={{width: 14, height: 14, borderRadius: 14, background: EMER}} />{n}
          </div>
        );
      })}
      <div style={{position: 'absolute', right: 40, bottom: 34, padding: '14px 32px', borderRadius: 30, background: 'linear-gradient(100deg,#059669,#34D399)', color: '#fff', fontSize: 32, fontWeight: 800, transform: `scale(${t >= EV.followup ? pop : 0})`, transformOrigin: 'right bottom', boxShadow: '0 12px 28px rgba(16,185,129,0.45)'}}>
        Follow-up sent ✓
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
        <div style={{position: 'absolute', left: 540 - wBadge / 2, top: L.badge_y - 34, width: wBadge, height: 68, borderRadius: 24, background: 'linear-gradient(100deg,#065F46,#34D399)', color: '#fff', fontSize: 44, fontWeight: 800,
          display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: badgeU, transform: `scale(${0.85 + 0.15 * badgeU})`, boxShadow: '0 14px 34px rgba(16,185,129,0.35)', fontFamily: FONTS['Inter']}}>
          {row.cmd}
          <Brackets w={wBadge} h={68} pad={lerp(40, 16, badgeU)} op={badgeU} />
        </div>
      ) : null}
      {t < EV.finale ? row.apps.map((app, c) => <Tile key={app.id} app={app} p={poses[c]} />) : null}
      {inShelf ? row.apps.map((app, c) => (
        <React.Fragment key={app.id}>
          <div style={{position: 'absolute', left: heroPos(c).x - 100, width: 200, top: heroPos(c).y + C.layout.names_dy - 22, textAlign: 'center', fontSize: 21, fontWeight: 700, color: '#065F46', opacity: poses[c].label, whiteSpace: 'nowrap', fontFamily: FONTS['Inter']}}>
            {app.name}
          </div>
          <Sparkles x={heroPos(c).x} y={heroPos(c).y} size={C.hero.tile} t0={row.acts[c]} t={t} seed={app.id} />
        </React.Fragment>
      )) : null}
      {r === 0 ? <><DeployCard t={t} fps={fps} /><Teaser t={t} fps={fps} /></> : null}
      {r === 1 ? <EmailCard t={t} fps={fps} /> : null}
      {r === 2 ? <TaskCard t={t} fps={fps} /> : null}
      {r === 3 ? <LedgerCard t={t} fps={fps} /> : null}
      {r === 4 ? <ChatPieces t={t} fps={fps} /> : null}
      {r === 5 ? <NotesCard t={t} fps={fps} /> : null}
    </AbsoluteFill>
  );
};

const SpeedLines: React.FC<{t: number}> = ({t}) => (
  <>
    {ROWS.slice(0, 5).map((_, r) => {
      const u = (t - outT(r) + 0.02) / 0.62;
      if (u < 0 || u > 1) return null;
      return Array.from({length: 26}).map((__, k) => {
        const len = 260 + 360 * random(`sl${r}${k}`);
        const x = 40 + 1000 * random(`sx${r}${k}`);
        const y = lerp(1500, -len, easeOut(u) * 0.9 + 0.1 * u) + 300 * random(`sy${r}${k}`);
        return <div key={`${r}-${k}`} style={{position: 'absolute', left: x, top: y, width: 3, height: len, borderRadius: 3, background: `linear-gradient(to top, rgba(52,211,153,0), rgba(52,211,153,0.8))`, opacity: Math.sin(Math.PI * u)}} />;
      });
    })}
  </>
);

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
      {sw > 0 ? (
        <div style={{position: 'absolute', left: left - 16, top: rowY, width: (gw + 32) * sw, height: g.cell + 28, borderRadius: 26, background: 'linear-gradient(90deg,#059669,#34D399)', boxShadow: '0 0 40px rgba(52,211,153,0.55)', overflow: 'hidden', zIndex: 0}} />
      ) : null}
      {sw >= 1 ? <div style={{position: 'absolute', left: left - 16, top: rowY, width: gw + 32, height: g.cell + 28, transform: `scale(${1 + 0.0 * lock})`}}><Brackets w={gw + 32} h={g.cell + 28} pad={lerp(34, 14, lock)} len={34} thick={7} color="#047857" op={clamp01(lock)} /></div> : null}
      {flash > 0 ? <div style={{position: 'absolute', left: left - 28, top: top - 28, width: gw + 56, height: gh + 56, borderRadius: 38, border: '5px solid #EF4444', boxShadow: '0 0 44px rgba(239,68,68,0.6), inset 0 0 40px rgba(239,68,68,0.25)', opacity: flash}} /> : null}
    </>
  );
  return (
    <>
      <div style={{position: 'absolute', left: 100, width: 880, top: 1262 + (1 - pillK) * 260, height: 124, borderRadius: 62, background: '#fff', opacity: clamp01((t - EV.pill) * 6), boxShadow: '0 26px 64px rgba(17,24,39,0.16), 0 3px 10px rgba(17,24,39,0.06)',
        display: 'flex', alignItems: 'center', padding: '0 26px', gap: 24, fontFamily: FONTS['Inter']}}>
        <div style={{width: 76, height: 76, borderRadius: 76, background: 'linear-gradient(135deg,#065F46,#34D399)'}} />
        <div style={{flex: 1, fontSize: 38, fontWeight: typed ? 800 : 500, color: typed ? INK : '#9CA3AF', letterSpacing: typed ? 3 : 0, display: 'flex', alignItems: 'center'}}>
          {typed ? 'APPS'.slice(0, typed) : 'Add a comment...'}
          {t >= EV.type[0] - 0.2 ? <span style={{display: 'inline-block', width: 4, height: 44, marginLeft: 4, background: INK, opacity: cursorOn ? 1 : 0}} /> : null}
        </div>
        <div style={{padding: '16px 40px', borderRadius: 40, fontSize: 34, fontWeight: 800, color: post > 0 ? '#fff' : '#9CA3AF', background: post > 0 ? `rgb(${lerp(229, 59, post)},${lerp(231, 130, post)},${lerp(235, 246, post)})` : '#E5E7EB',
          boxShadow: post > 0 ? `0 0 ${36 * post}px rgba(59,130,246,${0.7 * post})` : undefined}}>Post</div>
      </div>
    </>
  );
};

// ---------- scene ----------
export const Saas30: React.FC<{end_s?: number; t0?: number}> = ({t0 = 0}) => {
  const frame = useCurrentFrame();
  const {fps, width: vw} = useVideoConfig();
  const k = vw / 1080; // all layout numbers are in 1080 x 1920 units; the 4K master just scales them
  const t = frame / fps + t0; // t0 only for montage samples (jump to a later part of the timeline)
  const deep = easeIO((t - 26.9) / 0.7) * (1 - easeIO((t - 34.9) / 0.6));
  const breathe = 1 + 0.05 * Math.sin(t * 1.4);
  const count = allActs.filter((x) => t >= x).length;
  const barOp = clamp01((t - 6.7) / 0.4) * (1 - clamp01((t - (EV.finale - 0.1)) / 0.4));
  // hook
  const aU = spring({frame: t * fps, fps, config: {damping: 11, stiffness: 120, mass: 0.8}});
  const aFade = 1 - easeIO((t - 0.85) / 0.7);
  const ring = (t - EV.burst) / 1.15, ring2 = (t - EV.burst - 0.1) / 1.2;
  // highlighter band
  const hlStart = EV.hl, hlJump = EV.hl_jump;
  const midY = cellPos(2, 0, 'm').y, topY = cellPos(0, 0, 'm').y;
  const band = (() => {
    if (t < hlStart || t > EV.collapse + 0.6) return null;
    const jump = easeIO((t - hlJump) / 0.22);
    const y = lerp(midY, topY, jump);
    const op = clamp01((t - hlStart) / 0.12) * (1 - clamp01((t - (EV.collapse + 0.15)) / 0.4));
    return {y, op};
  })();
  const mw = 5 * C.matrix.cell + 4 * C.matrix.gap;
  return (
    <AbsoluteFill style={{background: '#FFFFFF', overflow: 'hidden'}}>
    <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, transform: `scale(${k})`, transformOrigin: '0 0', fontFamily: FONTS['Inter'], overflow: 'hidden'}}>
      <AbsoluteFill style={{backgroundImage: 'radial-gradient(circle, rgba(17,24,39,0.075) 1.6px, transparent 2.2px)', backgroundSize: '36px 36px', backgroundPosition: '18px 18px'}} />
      <div style={{position: 'absolute', left: 540 - 760, top: 880 - 760, width: 1520, height: 1520, borderRadius: 1520, transform: `scale(${breathe})`,
        background: 'radial-gradient(circle, rgba(110,231,183,0.18) 0%, rgba(110,231,183,0.09) 38%, rgba(110,231,183,0) 68%)'}} />
      <div style={{position: 'absolute', left: 540 - 760, top: 880 - 760, width: 1520, height: 1520, borderRadius: 1520, transform: `scale(${breathe * 1.03})`, opacity: deep,
        background: 'radial-gradient(circle, rgba(45,212,191,0.34) 0%, rgba(45,212,191,0.16) 40%, rgba(45,212,191,0) 70%)'}} />
      {/* hook: shockwave + asterisk */}
      {ring > 0 && ring < 1 ? <div style={{position: 'absolute', left: 540 - 900 * easeOut(ring), top: 960 - 900 * easeOut(ring), width: 1800 * easeOut(ring), height: 1800 * easeOut(ring), borderRadius: 2000, border: `${7 * (1 - ring) + 1}px solid rgba(52,211,153,${0.9 * (1 - ring)})`, boxShadow: `0 0 50px rgba(110,231,183,${0.5 * (1 - ring)})`}} /> : null}
      {ring2 > 0 && ring2 < 1 ? <div style={{position: 'absolute', left: 540 - 760 * easeOut(ring2), top: 960 - 760 * easeOut(ring2), width: 1520 * easeOut(ring2), height: 1520 * easeOut(ring2), borderRadius: 2000, border: `3px solid rgba(110,231,183,${0.7 * (1 - ring2)})`}} /> : null}
      {aFade > 0.003 ? <div style={{position: 'absolute', left: 540 - 190, top: 960 - 190, width: 380, height: 380, opacity: aFade, transform: `scale(${aU * (1 + 0.1 * clamp01((t - 0.7) / 0.2)) * (0.6 + 0.4 * aFade)})`}}><Asterisk size={380} rot={t * 14} /></div> : null}
      {/* highlighter band */}
      {band ? <div style={{position: 'absolute', left: 540 - mw / 2 - 22, top: band.y - C.matrix.cell / 2 - 16, width: mw + 44, height: C.matrix.cell + 32, borderRadius: 30, background: 'rgba(52,211,153,0.26)', border: '2.5px solid rgba(16,185,129,0.55)', boxShadow: '0 0 36px rgba(52,211,153,0.35)', opacity: band.op}} /> : null}
      {/* matrix tiles (before the shelf; rows 2-6 dissolve downward at the collapse) */}
      {ROWS.flatMap((row, r) => (t < EV.collapse || (r > 0 && t < EV.collapse + 1.0)) && t < row.in ? row.apps.map((app, c) => <Tile key={app.id} app={app} p={poseOf(r, c, t, fps)} />) : [])}
      {ROWS.map((_, r) => <RowGroup key={r} r={r} t={t} fps={fps} />)}
      <Finale t={t} fps={fps} part="back" />
      {t >= EV.finale ? ROWS.flatMap((row, r) => row.apps.map((app, c) => <Tile key={`f${app.id}`} app={app} p={poseOf(r, c, t, fps)} />)) : null}
      <Finale t={t} fps={fps} part="front" />
      <SpeedLines t={t} />
      {/* progress bar */}
      <div style={{position: 'absolute', left: 110, width: 860, top: L.progress_y - 36, opacity: barOp}}>
        <div style={{display: 'flex', justifyContent: 'flex-end', fontSize: 28, fontWeight: 800, color: '#065F46', fontVariantNumeric: 'tabular-nums', marginBottom: 12}}>{String(count).padStart(2, '0')}/30</div>
        <div style={{display: 'flex', gap: 4}}>
          {Array.from({length: 30}).map((_, k) => {
            const f = k < allActs.length ? easeOut((t - allActs[k]) / 0.3) : 0;
            return <div key={k} style={{flex: 1, height: 16, borderRadius: 6, background: '#E5E7EB', overflow: 'hidden'}}><div style={{width: `${f * 100}%`, height: '100%', background: 'linear-gradient(90deg,#065F46,#34D399)'}} /></div>;
          })}
        </div>
      </div>
      {/* header + footer (static) */}
      <div style={{position: 'absolute', left: 0, right: 0, top: L.header_y - 40, textAlign: 'center', fontSize: 54, fontWeight: 800, color: INK, letterSpacing: -1}}>
        ITCODLAB <span style={{background: 'linear-gradient(100deg,#065F46,#34D399)', WebkitBackgroundClip: 'text', color: 'transparent'}}>/ai</span>
      </div>
      <div style={{position: 'absolute', left: 90, width: 900, top: L.footer_y - 44, height: 88, borderRadius: 44, background: 'rgba(255,255,255,0.92)', boxShadow: '0 12px 34px rgba(17,24,39,0.10), 0 0 0 1.5px #E5E7EB', display: 'flex', alignItems: 'center'}}>
        {[['30', 'apps'], ['6', 'commands'], ['1', 'chat']].map(([n, l], i) => (
          <div key={l} style={{flex: 1, textAlign: 'center', fontSize: 30, fontWeight: 700, color: '#374151', borderLeft: i ? '2px solid #E5E7EB' : undefined}}>
            <span style={{color: '#059669', fontWeight: 800}}>{n}</span> {l}
          </div>
        ))}
      </div>
    </div>
    </AbsoluteFill>
  );
};
