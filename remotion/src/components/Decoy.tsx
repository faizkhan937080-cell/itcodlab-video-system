// Template 'decoy': "Cinema popcorn decoy trap" Hinglish reel (36 s, 9:16, loopable). Pure Remotion vector.
// Look = Faiz's style reference (vulture/diclofenac editorial-illustration reel): warm cream + sunset gradients, flat vectors with fine diagonal hatching,
// thin ink outlines, big condensed DIN-like headline on top, black label bar, tracked-caps caption bar with red edge.
// Times come from decoy/decoy.json (same file scripts/decoy_plan.py reads). Captions come in as props (chunks).
import React from 'react';
import {AbsoluteFill, random, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {loadFont} from '@remotion/google-fonts/BarlowCondensed';
import C from './decoy/decoy.json';

const {fontFamily: FONT} = loadFont('normal', {weights: ['500', '600', '700', '800']});
const EV0 = C.ev as any;
const L = C.layout as any;
const INK = '#1B1411', CREAM = '#F0E2CC', CREAM2 = '#E7D3AE', RED = '#C62E1F', TAN = '#C9A66B', PAPER = '#FFF8EA', GREYT = '#7A6A5C', SKY = '#D5DDDB';
const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
const easeOut = (x: number) => 1 - Math.pow(1 - clamp01(x), 3);
const easeIO = (x: number) => { const k = clamp01(x); return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; };
const seg = (t: number, a: number, d: number) => clamp01((t - a) / d);
const BEAT = 60 / 118;

// ---------- flat popcorn tub: red/cream stripes, ink outline, fine diagonal hatch, light rim on the right edge ----------
const Tub: React.FC<{seed: string; w: number; kernels?: number; id: string}> = ({seed, w, kernels = 46, id}) => {
  const ks = Array.from({length: kernels}, (_, i) => {
    const a = random(`${seed}a${i}`), b = random(`${seed}b${i}`), c = random(`${seed}c${i}`);
    const x = 100 + (a * 2 - 1) * 84 * Math.sqrt(0.4 + 0.6 * b);
    const dome = 1 - Math.pow((x - 100) / 90, 2);
    const y = 84 - (0.15 + 0.85 * b) * 74 * Math.max(0.15, dome);
    return {x, y, r: 12 + c * 8, rot: a * 360, tone: Math.floor(c * 3)};
  }).sort((p, q) => p.y - q.y);
  const tones = ['#FFF3D6', '#F6E2B0', '#E9CD8E'];
  return (
    <svg width={w} height={w * 1.3} viewBox="0 0 200 260" style={{overflow: 'visible'}}>
      <defs>
        <clipPath id={`cb${id}`}><path d="M22 88 L178 88 L158 250 L42 250 Z" /></clipPath>
        <pattern id={`ht${id}`} width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(62)"><line x1="0" y1="0" x2="0" y2="6" stroke="#fff" strokeOpacity="0.38" strokeWidth="1" /></pattern>
        <linearGradient id={`sh${id}`} x1="0" x2="1"><stop offset="0" stopColor="#fff" stopOpacity="0.16" /><stop offset="0.6" stopColor="#fff" stopOpacity="0" /><stop offset="1" stopColor="#3A0F0A" stopOpacity="0.32" /></linearGradient>
      </defs>
      <ellipse cx="100" cy="254" rx="70" ry="6" fill={INK} opacity="0.22" />
      <g clipPath={`url(#cb${id})`}>
        <rect x="0" y="80" width="200" height="180" fill={PAPER} />
        {Array.from({length: 7}, (_, i) => {
          const x0 = 22 + i * (156 / 7), x1 = 42 + i * (116 / 7);
          return i % 2 === 0 ? <path key={i} d={`M${x0} 88 L${x0 + 156 / 7} 88 L${x1 + 116 / 7} 250 L${x1} 250 Z`} fill={RED} /> : null;
        })}
        <rect x="0" y="80" width="200" height="180" fill={`url(#ht${id})`} />
        <rect x="0" y="80" width="200" height="180" fill={`url(#sh${id})`} />
      </g>
      <path d="M22 88 L178 88 L158 250 L42 250 Z" fill="none" stroke={INK} strokeWidth="2.4" strokeLinejoin="round" />
      <path d="M176 90 L157 248" stroke="#FFE9B8" strokeWidth="1.6" opacity="0.85" />
      <path d="M22 88 L178 88 L172 101 L28 101 Z" fill={PAPER} stroke={INK} strokeWidth="2.2" strokeLinejoin="round" />
      {ks.map((k, i) => (
        <g key={i} transform={`translate(${k.x} ${k.y}) rotate(${k.rot})`}>
          <circle cx="0" cy="0" r={k.r} fill={tones[k.tone]} stroke={INK} strokeWidth="1.4" />
          <circle cx={k.r * 0.5} cy={-k.r * 0.3} r={k.r * 0.62} fill={tones[(k.tone + 1) % 3]} stroke={INK} strokeWidth="1.1" />
          <path d={`M${-k.r * 0.7} ${k.r * 0.2} L${k.r * 0.1} ${-k.r * 0.7}`} stroke="#C9A66B" strokeWidth="1" opacity="0.7" />
        </g>
      ))}
    </svg>
  );
};

// flat editorial label (price pills etc.)
const Flat: React.FC<{children: React.ReactNode; dark?: boolean; style?: React.CSSProperties}> = ({children, dark, style}) => (
  <div style={{background: dark ? 'rgba(27,20,17,0.88)' : PAPER, border: `2.5px solid ${INK}`, borderRadius: 10, fontFamily: FONT, fontWeight: 800, color: dark ? PAPER : INK, ...style}}>{children}</div>
);
const NAMES = ['SMALL', 'MEDIUM', 'LARGE'];
const PRICE = ['₹180', '₹340', '₹370'];

const Ring: React.FC<{k: number; cx: number; cy: number; rx: number; ry: number; sc?: number}> = ({k, cx, cy, rx, ry, sc = 1}) => (
  <svg style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', pointerEvents: 'none'}} width={1080} height={1920}>
    <g transform={`translate(${cx} ${cy}) scale(${sc})`}>
      <path d={`M${-rx * 0.1} ${-ry} C${rx * 0.9} ${-ry * 1.05} ${rx * 1.08} ${ry * 0.4} ${rx * 0.5} ${ry * 0.95} C${-rx * 0.3} ${ry * 1.12} ${-rx * 1.1} ${ry * 0.6} ${-rx * 1.0} ${-ry * 0.2} C${-rx * 0.9} ${-ry * 0.95} ${rx * 0.3} ${-ry * 1.1} ${rx * 0.75} ${-ry * 0.8}`}
        fill="none" stroke={RED} strokeWidth={11} strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - easeOut(k)} />
    </g>
  </svg>
);

const Cup: React.FC<{h: number}> = ({h}) => (
  <svg width={h * 0.72} height={h} viewBox="0 0 72 100">
    <defs><pattern id="cuph" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(62)"><line x1="0" y1="0" x2="0" y2="5" stroke="#fff" strokeOpacity="0.4" strokeWidth="1" /></pattern></defs>
    <path d="M8 22 L64 22 L56 96 L16 96 Z" fill={PAPER} stroke={INK} strokeWidth="2.4" strokeLinejoin="round" />
    <path d="M11 50 L61 50 L58 74 L14 74 Z" fill={RED} stroke={INK} strokeWidth="2" /><path d="M8 22 L64 22 L56 96 L16 96 Z" fill="url(#cuph)" />
    <rect x="4" y="10" width="64" height="12" rx="4" fill={CREAM2} stroke={INK} strokeWidth="2.2" /><rect x="10" y="3" width="52" height="8" rx="3" fill={PAPER} stroke={INK} strokeWidth="2" />
  </svg>
);

export type DecoyCap = {s: number; e: number; words: {w: string; key?: boolean; t: number}[]};
const headList = (EV: any, end: number): {a: number; b: number; big: string; label: string; red?: boolean}[] => [
  {a: 0.2, b: EV.cut2, big: 'THE TRAP?', label: 'CINEMA POPCORN'},
  {a: EV.cut2 + 0.15, b: EV.whip, big: '+₹30', label: 'FOR A LARGE · SMART DEAL?', red: true},
  {a: EV.whip + 0.2, b: EV.card, big: 'NOT FOR SALE', label: 'THE MEDIUM TUB'},
  {a: EV.wipe + 0.1, b: EV.s5, big: '70% → 82%', label: 'ILLUSTRATIVE EXAMPLE', red: true},
  {a: EV.s5, b: EV.back, big: 'EVERYWHERE', label: 'SAME TRICK, DIFFERENT SHELF'},
  {a: EV.back + 0.1, b: end, big: 'PAUSE ONE SECOND', label: 'BEFORE THE SMART DEAL'},
];

export const Decoy: React.FC<{t0?: number; caps?: DecoyCap[]; handle?: string; ev?: any; end?: number}> = ({t0 = 0, caps = [], handle = '@integrityhospital', ev, end = C.end}) => {
  const EV: any = ev ?? EV0;
  const HEAD = headList(EV, end);
  const frame = useCurrentFrame();
  const {fps, width: VW} = useVideoConfig();
  const S = VW / 1080; // design is 1080x1920; scale to any output size (preview 0.5x, 4K final)
  const t = frame / fps + t0;
  const sp = (a: number, cfg: any = {damping: 11, stiffness: 150, mass: 0.7}) => spring({frame: Math.max(0, (t - a) * fps), fps, config: cfg});
  const base = L.baseline, cx: number[] = L.cx, ws: number[] = L.w;
  const dark = t >= EV.whip + 0.09 && t < EV.wipe + 0.1;
  const sc2 = t >= EV.cut2 && t < EV.whip;
  const punch = sc2 ? 1.18 : 1 + 0.06 * easeIO(seg(t, EV.circle, EV.cut2 - EV.circle));
  const whipOut = easeIO(seg(t, EV.whip - 0.1, 0.18));
  const wipeK = easeOut(seg(t, EV.wipe, 0.2));
  const backK = easeOut(seg(t, EV.back - 0.18, 0.18));
  const shakeK = t >= EV.stamp && t < EV.stamp + 0.12 ? 1 - (t - EV.stamp) / 0.12 : 0;
  const sx = shakeK * 4 * Math.sin(t * 160), sy = shakeK * 4 * Math.cos(t * 190);
  const greyK = easeOut(seg(t, EV.grey, 0.3));
  const beatP = 1 + 0.04 * Math.max(0, Math.cos((t % BEAT) / BEAT * Math.PI * 2)) ** 3;

  const tubStates = [0, 1, 2].map((i) => {
    const enter = t < EV.cut2 ? sp(EV.tub[i]) : 1;
    const dip = t >= EV.dip ? 12 * easeIO(seg(t, EV.dip, 0.7)) : 0;
    return {rise: (1 - enter) * 560, dip};
  });

  // headline (big condensed + label bar), per scene
  const headline = (dk: boolean) => {
    const h = HEAD.find((x) => t >= x.a && t < x.b + 0.001);
    if (!h || (t >= EV.card && t < EV.wipe && !(t < EV.card))) return null;
    const k = easeOut(seg(t, h.a, 0.28));
    const out = 1 - easeIO(seg(t, h.b - 0.12, 0.12));
    return (
      <div style={{position: 'absolute', left: 0, right: 0, top: 318, textAlign: 'center', opacity: k * out, transform: `translateY(${(1 - k) * -40}px)`}}>
        <div style={{fontFamily: FONT, fontWeight: 800, fontSize: h.big.length > 10 ? 132 : 176, lineHeight: 1, color: h.red ? RED : dk ? PAPER : INK, letterSpacing: 2}}>{h.big}</div>
        <div style={{display: 'inline-block', marginTop: 12, background: dk ? PAPER : INK, color: dk ? INK : PAPER, fontFamily: FONT, fontWeight: 700, fontSize: 44, letterSpacing: 6, padding: '6px 26px'}}>{h.label}</div>
      </div>
    );
  };

  // concession counter + tubs + price pills
  const counter = (dk: boolean) => (
    <div style={{position: 'absolute', left: 30, top: base - 2, width: 920, height: 184}}>
      <svg width={920} height={184} style={{overflow: 'visible'}}>
        <defs><pattern id={`wd${dk ? 'd' : 'l'}`} width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(62)"><line x1="0" y1="0" x2="0" y2="8" stroke="#fff" strokeOpacity="0.28" strokeWidth="1" /></pattern></defs>
        <rect x="0" y="0" width="920" height="16" rx="3" fill={dk ? '#7A2A1C' : CREAM2} stroke={INK} strokeWidth="2.5" />
        <rect x="14" y="16" width="892" height="168" fill={dk ? '#5A1F16' : TAN} stroke={INK} strokeWidth="2.5" />
        <rect x="14" y="16" width="892" height="168" fill={`url(#wd${dk ? 'd' : 'l'})`} />
      </svg>
    </div>
  );
  const tubLayer = (mode: 'light' | 'dark') => (
    <AbsoluteFill>
      {counter(mode === 'dark')}
      {[0, 1, 2].map((i) => {
        const w = ws[i];
        const focusSmall = i === 0 && sc2;
        const gr = mode === 'dark' && i === 1 ? greyK : 0;
        const rim = mode === 'dark' && i === 2 && t >= EV.card ? 'drop-shadow(0 0 26px rgba(255,236,190,0.95))' : '';
        return (
          <div key={i} style={{position: 'absolute', left: cx[i] - w / 2, top: base - w * 1.3 + tubStates[i].rise + tubStates[i].dip + 6, width: w, opacity: focusSmall ? 0.35 : 1,
            filter: `${focusSmall ? 'blur(4px)' : ''} grayscale(${gr}) ${gr ? `brightness(${1 - 0.12 * gr})` : ''} ${rim}`, transform: `scale(${1 - 0.06 * gr})`, transformOrigin: '50% 100%'}}>
            <Tub seed={`t${i}`} w={w} kernels={i === 2 ? 60 : i === 1 ? 50 : 40} id={`${mode}${i}`} />
          </div>
        );
      })}
      {[0, 1, 2].map((i) => {
        const k = easeOut(seg(t, EV.pills + i * 0.06, 0.26));
        return (
          <Flat key={i} dark={false} style={{position: 'absolute', left: cx[i] - 96, top: base + 30 + (1 - k) * 30, width: 192, padding: '4px 0 6px', textAlign: 'center', fontSize: 46, lineHeight: 1.05, opacity: k * (i === 0 && sc2 ? 0.35 : 1)}}>
            <span style={{fontSize: 22, fontWeight: 600, display: 'block', letterSpacing: 4, color: GREYT}}>{NAMES[i]}</span>{PRICE[i]}
          </Flat>
        );
      })}
    </AbsoluteFill>
  );

  // ----- scene 3: sunset, grey medium, DECOY stamp, info card as headline -----
  const stampK = seg(t, EV.stamp, 0.1);
  const cardK = easeOut(seg(t, EV.card, 0.3));
  const scene3 = (
    <AbsoluteFill style={{background: 'linear-gradient(180deg,#F5B15E 0%,#EA8A45 34%,#C9502F 66%,#8C2B20 100%)'}}>
      <div style={{position: 'absolute', left: 640, top: 520, width: 300, height: 300, borderRadius: 150, background: 'radial-gradient(circle,#FFF1B8 0%,#FFD27A 70%,#F7B261 100%)', opacity: 0.9}} />
      <div style={{transform: `translate(${sx}px,${sy}px)`}}>
        {tubLayer('dark')}
        {t >= EV.stamp ? (
          <div style={{position: 'absolute', left: cx[1] - 160, top: base - 270, width: 320, textAlign: 'center', transform: `rotate(-12deg) scale(${stampK < 1 ? 2.3 - 1.3 * easeOut(stampK) : 1})`, opacity: easeOut(stampK * 4)}}>
            <div style={{border: `9px solid ${RED}`, borderRadius: 8, color: RED, fontFamily: FONT, fontWeight: 800, fontSize: 96, padding: '0 16px', background: PAPER, letterSpacing: 6}}>DECOY</div>
          </div>
        ) : null}
      </div>
      {headline(true)}
      {t >= EV.card ? (
        <div style={{position: 'absolute', left: 80, top: 318 + (1 - cardK) * 120, width: 840, opacity: cardK, background: PAPER, border: `3px solid ${INK}`, padding: '16px 28px', textAlign: 'center'}}>
          <div style={{fontFamily: FONT, fontWeight: 800, fontSize: 84, color: INK, letterSpacing: 3, lineHeight: 1}}>THE DECOY EFFECT</div>
          <div style={{fontFamily: FONT, fontWeight: 600, fontSize: 38, color: RED, letterSpacing: 4, marginTop: 8}}>MAKES THE EXPENSIVE OPTION FEEL LIKE A BARGAIN</div>
        </div>
      ) : null}
    </AbsoluteFill>
  );

  // ----- scene 4: pale blue-grey, two flat infographic panels -----
  const row = (name: string, seedN: number, pct: number, color: string, tag: string | undefined, counterAt: number) => {
    const k = easeOut(seg(t, counterAt, 0.45));
    const v = Math.round(pct * k);
    return (
      <div style={{display: 'flex', alignItems: 'center', gap: 20, height: 92}}>
        <div style={{width: 86, height: 100, position: 'relative'}}><div style={{position: 'absolute', left: 0, top: 6, transform: 'scale(0.3)', transformOrigin: '0 0', width: 260}}><Tub seed={`t${seedN}`} w={260} kernels={22} id={`r${name}${seedN}${tag ?? ''}`} /></div></div>
        <div style={{width: 150, fontFamily: FONT, fontWeight: 800, color: INK, fontSize: 40, letterSpacing: 2}}>{name.toUpperCase()}{tag ? <span style={{marginLeft: 10, fontSize: 22, background: RED, color: PAPER, padding: '1px 8px', letterSpacing: 2}}>{tag}</span> : null}</div>
        <div style={{flex: 1, height: 34, background: 'rgba(27,20,17,0.12)', border: `2px solid ${INK}`, overflow: 'hidden'}}><div style={{width: `${pct * k}%`, height: '100%', background: color}} /></div>
        <div style={{width: 120, textAlign: 'right', fontFamily: FONT, fontWeight: 800, fontSize: 62, color: color === '#9A8F84' ? GREYT : color}}>{v}%</div>
      </div>
    );
  };
  const card4a = easeOut(seg(t, EV.wipe + 0.1, 0.25));
  const card4b = easeOut(seg(t, EV.card2, 0.3));
  const sheen = seg(t, EV.bar2 + 0.45, 0.25);
  const panelHead = (txt: string, bg: string) => <div style={{display: 'inline-block', background: bg, color: PAPER, fontFamily: FONT, fontWeight: 700, fontSize: 36, letterSpacing: 5, padding: '2px 22px', marginBottom: 6}}>{txt}</div>;
  const scene4 = (
    <AbsoluteFill style={{background: 'linear-gradient(180deg,#CFD9D7 0%,#E6EBE7 70%,#DCD4C4 100%)'}}>
      {headline(false)}
      <div style={{position: 'absolute', left: 70, top: 600 + (1 - card4a) * 60, width: 840, height: 290, padding: '16px 26px', opacity: card4a, boxSizing: 'border-box', borderTop: `4px solid ${INK}`}}>
        {panelHead('WITHOUT DECOY', INK)}
        {row('Small', 0, 70, INK, undefined, EV.bar1)}
        {row('Large', 2, 30, '#9A8F84', undefined, EV.bar1)}
      </div>
      {t >= EV.card2 - 0.02 ? (
        <div style={{position: 'absolute', left: 70, top: 905 + (1 - card4b) * 200, width: 840, height: 370, padding: '16px 26px', opacity: card4b, boxSizing: 'border-box', borderTop: `4px solid ${RED}`}}>
          {panelHead('WITH ₹340 DECOY', RED)}
          {row('Small', 0, 18, '#9A8F84', undefined, EV.bar2)}
          <div style={{opacity: 0.55, filter: 'grayscale(1)'}}>{row('Medium', 1, 0, '#9A8F84', 'DECOY', EV.bar2)}</div>
          <div style={{position: 'relative'}}>{row('Large', 2, 82, RED, undefined, EV.bar2)}
            {sheen > 0 && sheen < 1 ? <div style={{position: 'absolute', top: 30, left: 260 + 440 * sheen, width: 24, height: 40, background: 'rgba(255,255,255,0.85)', filter: 'blur(5px)', transform: 'skewX(-20deg)'}} /> : null}</div>
        </div>
      ) : null}
    </AbsoluteFill>
  );

  // ----- scene 5: three flat editorial cards, fanned -----
  const tilt = [-3, 0, 3];
  const cardsLayer = (
    <AbsoluteFill style={{background: `linear-gradient(180deg,#F4E8D2,${CREAM})`}}>
      {headline(false)}
      {[0, 1, 2].map((i) => {
        const k = t >= EV.cards[i] ? Math.min(1.04, sp(EV.cards[i], {damping: 13, stiffness: 170, mass: 0.7})) : 0;
        return (
          <Flat key={i} style={{position: 'absolute', left: 100, top: 590 + i * 265, width: 780, height: 245, padding: '10px 28px', boxSizing: 'border-box', transform: `translateX(${(1 - k) * 900}px) rotate(${tilt[i]}deg) scale(${1 - 0.12 * backK})`, opacity: (t >= EV.cards[i] ? 1 : 0) * (1 - backK)}}>
            <div style={{fontSize: 32, letterSpacing: 6, color: RED}}>{['COFFEE SIZES', 'STREAMING PLANS', 'PHONE STORAGE'][i]}</div>
            {i === 0 ? (
              <div style={{display: 'flex', justifyContent: 'center', alignItems: 'flex-end', gap: 80, marginTop: 6}}>
                {[110, 140, 170].map((h, j) => (<div key={j} style={{padding: j === 1 ? 8 : 0, border: j === 1 ? `4px dashed ${RED}` : 'none', borderRadius: 10}}><Cup h={h * 0.9} /></div>))}
              </div>
            ) : null}
            {i === 1 ? (
              <div style={{display: 'flex', gap: 20, marginTop: 6, height: 150}}>
                {['BASIC', 'STANDARD', 'PREMIUM'].map((n, j) => (
                  <div key={n} style={{flex: 1, padding: '8px 6px', textAlign: 'center', background: j === 2 ? 'rgba(198,46,31,0.12)' : CREAM, border: `${j === 2 ? 4 : 2.5}px solid ${j === 2 ? RED : INK}`, filter: j === 1 ? 'grayscale(1)' : 'none', opacity: j === 1 ? 0.65 : 1, position: 'relative'}}>
                    <div style={{fontSize: 28, color: GREYT, fontWeight: 600, letterSpacing: 3}}>{n}</div><div style={{fontSize: 60, lineHeight: 1}}>{['₹199', '₹499', '₹649'][j]}</div>
                    {j === 1 ? <div style={{position: 'absolute', left: '50%', top: 98, transform: 'translateX(-50%)', background: RED, color: PAPER, padding: '0 14px', fontSize: 26, letterSpacing: 3}}>DECOY</div> : null}
                  </div>
                ))}
              </div>
            ) : null}
            {i === 2 ? (
              <div style={{display: 'flex', gap: 20, marginTop: 14, justifyContent: 'center'}}>
                {['128GB', '256GB', '512GB'].map((n, j) => (
                  <div key={n} style={{width: 210, height: 130, background: CREAM, border: `${j === 1 ? 5 : 2.5}px solid ${j === 1 ? RED : INK}`, filter: j === 1 ? 'grayscale(1)' : 'none', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 62, color: j === 1 ? GREYT : INK}}>{n}</div>
                ))}
              </div>
            ) : null}
          </Flat>
        );
      })}
    </AbsoluteFill>
  );

  // ----- scenes 1, 2, 6 (cream + sun disc) -----
  const ringK = seg(t, EV.circle, 0.3);
  const arrowK = easeOut(seg(t, EV.arrow, 0.26));
  const badgeS = t >= EV.badge ? sp(EV.badge, {damping: 7, stiffness: 190, mass: 0.6}) : 0;
  const checkK = t >= EV.check ? sp(EV.check) : 0;
  const pulse6 = t >= EV.back && t < EV.back + 0.5 ? 1 + 0.04 * Math.sin(((t - EV.back) / 0.5) * Math.PI) : 1;
  const hs = easeOut(seg(t, EV.handle, 0.5)) * 0.55;
  const lightScene = (
    <AbsoluteFill style={{background: `linear-gradient(180deg,#F6EBD6 0%,${CREAM} 100%)`}}>
      <div style={{position: 'absolute', left: 620, top: 470, width: 340, height: 340, borderRadius: 170, background: 'radial-gradient(circle,#FFF1B8 0%,#FFDC8A 60%,#F7B261 100%)', opacity: 0.85}} />
      {headline(false)}
      <div style={{position: 'absolute', inset: 0, transform: `scale(${punch})`, transformOrigin: sc2 ? '620px 880px' : '540px 880px'}}>
        {tubLayer('light')}
        {t >= EV.circle && (t < EV.cut2 || t >= EV.back) ? <Ring k={t >= EV.back ? 1 : ringK} cx={cx[1]} cy={base - 150} rx={ws[1] * 0.62} ry={ws[1] * 0.98} sc={pulse6} /> : null}
        {sc2 ? (
          <>
            <svg style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}} width={1080} height={1920}>
              <path d={`M${cx[1] + 20} ${base + 122} Q${(cx[1] + cx[2]) / 2} ${base + 190} ${cx[2] - 30} ${base + 122}`} fill="none" stroke={INK} strokeWidth={5} strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - arrowK} />
              {arrowK > 0.9 ? <path d={`M${cx[2] - 56} ${base + 128} L${cx[2] - 28} ${base + 120} L${cx[2] - 40} ${base + 148}`} fill="none" stroke={INK} strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" /> : null}
            </svg>
            {t >= EV.badge ? <div style={{position: 'absolute', left: (cx[1] + cx[2]) / 2 - 130, top: base + 150, width: 260, textAlign: 'center', transform: `scale(${badgeS * beatP})`}}>
              <div style={{background: RED, color: PAPER, border: `3px solid ${INK}`, fontFamily: FONT, fontWeight: 800, fontSize: 52, letterSpacing: 3, padding: '0 0 2px'}}>+₹30 ONLY</div></div> : null}
            {t >= EV.check ? <svg style={{position: 'absolute', left: cx[2] + 105, top: base - 360, overflow: 'visible', transform: `scale(${checkK})`, transformOrigin: '30px 30px'}} width={60} height={60}>
              <circle cx={30} cy={30} r={28} fill="#3E8E4F" stroke={INK} strokeWidth={3} /><path d="M16 31 L26 41 L45 20" fill="none" stroke="#fff" strokeWidth={7} strokeLinecap="round" strokeLinejoin="round" /></svg> : null}
          </>
        ) : null}
      </div>
      {t >= EV.handle ? <div style={{position: 'absolute', left: 0, right: 0, top: 1090 + 120, textAlign: 'center', fontFamily: FONT, fontWeight: 600, fontSize: 40, color: INK, opacity: hs, letterSpacing: 6}}>{handle.toUpperCase()}</div> : null}
    </AbsoluteFill>
  );

  // ----- compose -----
  const slideA = -1080 * whipOut, slideB = 1080 * (1 - whipOut);
  const blur = whipOut > 0 && whipOut < 1 ? 10 : 0;
  const showLight = t < EV.whip + 0.1 || t >= EV.back;
  const showScene3 = t >= EV.whip - 0.1 && t < EV.wipe + 0.25;
  const showScene4 = t >= EV.wipe && t < EV.s5;
  const zoomOut4 = t >= EV.s5 - 0.16 ? 1 - 0.15 * easeIO(seg(t, EV.s5 - 0.16, 0.16)) : 1;
  const showScene5 = t >= EV.s5 - 0.001 && t < EV.back + 0.001;

  // ----- captions: tracked caps in an ink bar with a red edge; key word = red block -----
  const cap = caps.find((c) => t >= c.s - 0.02 && t < c.e + 0.18);
  const capLayer = cap ? (
    <div style={{position: 'absolute', left: 0, right: 0, top: 1920 * L.cap_y - 62, height: 124, display: 'flex', justifyContent: 'center', alignItems: 'center'}}>
      <div style={{display: 'flex', gap: 18, alignItems: 'center', background: 'rgba(27,20,17,0.93)', borderLeft: `12px solid ${RED}`, padding: '4px 34px 4px 26px'}}>
        {cap.words.map((w, i) => {
          const k = w.key ? spring({frame: Math.max(0, (t - w.t) * fps), fps, config: {damping: 10, stiffness: 220, mass: 0.5}}) : 0;
          return <span key={i} style={{fontFamily: FONT, fontWeight: 700, fontSize: 96, lineHeight: 1.12, letterSpacing: 5, textTransform: 'uppercase', color: PAPER, background: w.key ? RED : 'transparent', padding: w.key ? '0 16px' : 0, transform: `scale(${w.key ? 1 + 0.08 * Math.min(1, k) : 1})`, display: 'inline-block'}}>{w.w}</span>;
        })}
      </div>
    </div>
  ) : null;

  return (
    <AbsoluteFill style={{background: CREAM, overflow: 'hidden'}}>
    <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, transform: `scale(${S})`, transformOrigin: '0 0', fontFamily: FONT, overflow: 'hidden', background: CREAM}}>
      {showLight ? <div style={{position: 'absolute', inset: 0, transform: `translateX(${t < EV.whip + 0.1 ? slideA : 0}px)`, filter: blur && t < EV.whip + 0.1 ? `blur(${blur}px)` : 'none', opacity: t >= EV.wipe && t < EV.back ? 0 : 1}}>{lightScene}</div> : null}
      {showScene3 ? <div style={{position: 'absolute', inset: 0, transform: `translateX(${t < EV.whip + 0.1 ? slideB : 0}px)`, filter: blur ? `blur(${blur}px)` : 'none'}}>{scene3}</div> : null}
      {showScene4 ? <div style={{position: 'absolute', inset: 0, clipPath: t < EV.wipe + 0.2 ? `inset(0 ${50 * (1 - wipeK)}% 0 ${50 * (1 - wipeK)}%)` : 'none', transform: `scale(${zoomOut4})`, opacity: zoomOut4 < 1 ? zoomOut4 * 1.1 : 1}}>{scene4}</div> : null}
      {showScene5 ? <div style={{position: 'absolute', inset: 0}}>{cardsLayer}</div> : null}
      <div style={{position: 'absolute', inset: 0, opacity: 0.05, mixBlendMode: 'multiply', backgroundImage: "url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='220' height='220'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2'/></filter><rect width='220' height='220' filter='url(%23n)'/></svg>\")", pointerEvents: 'none'}} />
      {capLayer}
    </div>
    </AbsoluteFill>
  );
};
