// Template 'bloodtrap': "The NORMAL blood report trap" Hinglish reel (9:16). Pure Remotion vector, glass-card editorial look.
// Layout lock (design space 1080x1920): Zone B hero y 154..1363, Zone C subtitle dock y 1402..1574, Zone D (84%+) free of content.
// Scene starts come from props.sc (6 starts + end), captions from props.caps. Design is scaled to any composition size.
import React from 'react';
import {AbsoluteFill, Img, random, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {loadFont} from '@remotion/google-fonts/PlusJakartaSans';

const {fontFamily: FONT} = loadFont('normal', {weights: ['600', '700', '800']});
const NAVY = '#0A192F', ICE = '#F4F7FA', CORAL = '#FF5A5F', EMER = '#10B981', CYAN = '#0EA5E9', SLATE = '#64748B', NAVY2 = '#162640';
const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
const easeOut = (x: number) => 1 - Math.pow(1 - clamp01(x), 3);
const easeIO = (x: number) => { const k = clamp01(x); return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; };
const seg = (t: number, a: number, d: number) => clamp01((t - a) / d);
const BEAT = 60 / 118;

export type BTCap = {s: number; e: number; words: {w: string; key: boolean; t: number}[]};
type P = {caps?: BTCap[]; sc?: number[]; logo?: string};

const glass = (extra: React.CSSProperties = {}): React.CSSProperties => ({
  background: 'linear-gradient(160deg, rgba(255,255,255,0.96), rgba(236,243,250,0.9))', border: '2px solid rgba(255,255,255,0.95)', borderRadius: 44,
  boxShadow: '0 30px 70px rgba(10,25,47,0.16), inset 0 0 0 1.5px rgba(14,165,233,0.35), inset 0 -14px 30px rgba(14,165,233,0.06)', ...extra,
});

const Bg: React.FC<{t: number; dark: boolean}> = ({t, dark}) => {
  const dots = dark ? 'rgba(120,170,255,0.18)' : 'rgba(10,25,47,0.07)';
  const off = (t * 22) % 60;
  const ecg = 'M0 60 L120 60 L150 60 L170 20 L195 100 L215 60 L330 60 L360 60 L380 30 L405 90 L425 60 L540 60';
  const ex = -((t * 140) % 540);
  return (
    <AbsoluteFill style={{background: dark ? `radial-gradient(circle at 50% 35%, #12305a 0%, ${NAVY} 70%)` : `linear-gradient(180deg,#FFFFFF 0%,${ICE} 60%,#E9EFF6 100%)`}}>
      <div style={{position: 'absolute', inset: 0, backgroundImage: `radial-gradient(${dots} 2.4px, transparent 2.6px)`, backgroundSize: '60px 60px', backgroundPosition: `${off}px ${off * 0.6}px`}} />
      <div style={{position: 'absolute', left: -200 + 120 * Math.sin(t * 0.5), top: 300, width: 700, height: 700, borderRadius: 350, background: dark ? 'rgba(14,165,233,0.16)' : 'rgba(14,165,233,0.10)', filter: 'blur(90px)'}} />
      <div style={{position: 'absolute', left: 520 + 140 * Math.cos(t * 0.4), top: 900, width: 620, height: 620, borderRadius: 310, background: dark ? 'rgba(255,90,95,0.10)' : 'rgba(16,185,129,0.08)', filter: 'blur(100px)'}} />
      <svg width={1080} height={160} style={{position: 'absolute', left: 0, top: 640, opacity: dark ? 0.22 : 0.16}}>
        <g transform={`translate(${ex},0)`}>{[0, 1, 2, 3].map((i) => <path key={i} d={ecg} transform={`translate(${i * 540},0)`} fill="none" stroke={dark ? CYAN : NAVY} strokeWidth={4} strokeLinejoin="round" />)}</g>
      </svg>
    </AbsoluteFill>
  );
};

const Pill: React.FC<{children: React.ReactNode; bg: string; color?: string; size?: number; style?: React.CSSProperties}> = ({children, bg, color = '#fff', size = 40, style}) => (
  <div style={{display: 'inline-block', background: bg, color, fontWeight: 800, fontSize: size, letterSpacing: 1, padding: `${size * 0.22}px ${size * 0.6}px`, borderRadius: 999, ...style}}>{children}</div>
);

export const BloodTrap: React.FC<P> = ({caps = [], sc = [0, 5.8, 12.8, 26, 34.9, 43, 50.7], logo = 'assets/library/logos/integrity.png'}) => {
  const frame = useCurrentFrame();
  const {fps, width: VW} = useVideoConfig();
  const S = VW / 1080;
  const t = frame / fps;
  const sp = (a: number, cfg: any = {damping: 12, stiffness: 150, mass: 0.7}) => spring({frame: Math.max(0, (t - a) * fps), fps, config: cfg});
  const idx = Math.max(0, sc.findIndex((s, i) => i < 6 && t >= s && t < sc[i + 1]));
  const cur = t >= sc[6] ? 5 : idx;
  const d = (i: number) => sc[i + 1] - sc[i];
  const at = (i: number, f: number) => sc[i] + f * d(i);
  const beat = 1 + 0.025 * Math.max(0, Math.cos((t % BEAT) / BEAT * Math.PI * 2)) ** 3;
  const bob = (k = 0) => 8 * Math.sin(t * 2.2 + k);
  const sweep = (k = 0) => ((t * 0.83 + k) % 1.4);

  // ---------- scene 1: the report slab ----------
  const s1 = () => {
    const i = 0, up = sp(sc[i] + 0.05), circ = easeOut(seg(t, at(i, 0.64), 0.28)), shake = t >= at(i, 0.64) + 0.28 && t < at(i, 0.64) + 0.5 ? 3 * Math.sin(t * 200) : 0;
    const push = 1 + 0.07 * seg(t, sc[i], d(i));
    return (
      <div style={{position: 'absolute', inset: 0, transform: `scale(${push}) translate(${shake}px,${shake}px)`, transformOrigin: '540px 760px'}}>
        <div style={{position: 'absolute', left: 65, top: 230 + (1 - up) * 700 + bob(0), width: 950, height: 980, transform: `perspective(1400px) rotateX(${(1 - up) * -8}deg) scale(${beat})`, ...glass()}}>
          <div style={{padding: '70px 70px 0', fontSize: 92, fontWeight: 800, color: NAVY, lineHeight: 1.05, letterSpacing: -2}}>BLOOD SUGAR<br />REPORT</div>
          {[0, 1, 2, 3].map((r) => <div key={r} style={{margin: '34px 70px 0', height: 18, borderRadius: 9, background: 'rgba(100,116,139,0.18)', width: [780, 640, 720, 500][r]}} />)}
          <div style={{position: 'absolute', left: 70, top: 600, width: 810, textAlign: 'center'}}>
            <div style={{display: 'inline-block', background: 'rgba(16,185,129,0.14)', border: `5px solid ${EMER}`, borderRadius: 30, padding: '34px 54px', fontSize: 62, fontWeight: 800, color: '#047857', letterSpacing: 1}}>STATUS: NORMAL ✓</div>
          </div>
          <svg width={950} height={980} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
            <ellipse cx={475} cy={690} rx={440} ry={118} fill="none" stroke={CORAL} strokeWidth={16} strokeLinecap="round" strokeDasharray={2400} strokeDashoffset={2400 * (1 - circ)} transform="rotate(-4 475 690)" />
            {circ >= 1 ? [0, 1].map((k) => { const p = ((t - at(i, 0.84) + k * 0.4) % 0.8) / 0.8; return p >= 0 && t > at(i, 0.84) ? <ellipse key={k} cx={475} cy={690} rx={440 + p * 90} ry={118 + p * 60} fill="none" stroke={CORAL} strokeOpacity={1 - p} strokeWidth={8} /> : null; }) : null}
          </svg>
          <div style={{position: 'absolute', top: 0, bottom: 0, left: `${(sweep(0) - 0.2) * 100}%`, width: '14%', background: 'linear-gradient(100deg,transparent,rgba(255,255,255,0.75),transparent)', transform: 'skewX(-18deg)', pointerEvents: 'none'}} />
        </div>
      </div>
    );
  };

  // ---------- scene 2: fasting 98 gauge ----------
  const s2 = () => {
    const i = 1, drift = -40 + 80 * seg(t, sc[i], d(i));
    const ang = -90 + 180 * (0.05 + 0.6 * easeOut(seg(t, at(i, 0.08), 0.28)));
    const val = Math.round(98 * easeOut(seg(t, at(i, 0.1), 0.26)));
    const safe = sp(at(i, 0.52), {damping: 9, stiffness: 160, mass: 0.6}), clock = sp(at(i, 0.35));
    return (
      <div style={{position: 'absolute', inset: 0, transform: `translateX(${-drift * 0.3}px) scale(${beat})`, transformOrigin: '540px 760px'}}>
        <div style={{position: 'absolute', left: 65, top: 300 + bob(1), width: 950, height: 900, transform: `perspective(1400px) rotateY(${drift * 0.05}deg)`, ...glass()}}>
          <svg width={950} height={620} viewBox="0 0 950 620" style={{position: 'absolute', left: 0, top: 50}}>
            <path d="M115 520 A360 360 0 0 1 835 520" fill="none" stroke="#DCE5EE" strokeWidth={46} strokeLinecap="round" />
            <path d="M115 520 A360 360 0 0 1 835 520" fill="none" stroke={EMER} strokeWidth={46} strokeLinecap="round" strokeDasharray={1131} strokeDashoffset={1131 * (1 - 0.34 * easeOut(seg(t, at(i, 0.08), 0.28)))} />
            <g transform={`rotate(${ang} 475 520)`}><rect x={470} y={118} width={10} height={96} rx={5} fill={NAVY} /></g>
          </svg>
          <div style={{position: 'absolute', left: 0, right: 0, top: 330, textAlign: 'center', fontSize: 40, fontWeight: 700, color: SLATE, letterSpacing: 4}}>FASTING SUGAR:</div>
          <div style={{position: 'absolute', left: 0, right: 0, top: 380, textAlign: 'center', fontSize: 230, fontWeight: 800, color: NAVY, lineHeight: 1, letterSpacing: -6}}>{val}</div>
          <div style={{position: 'absolute', left: 0, right: 0, top: 620, textAlign: 'center', fontSize: 58, fontWeight: 700, color: SLATE}}>mg/dL</div>
          <div style={{position: 'absolute', left: 0, right: 0, top: 740, textAlign: 'center'}}>
            <div style={{position: 'relative', display: 'inline-block', transform: `scale(${safe})`}}>
              {[0, 1].map((k) => { const p = ((t * 1.9 + k * 0.5) % 1); return safe > 0.9 ? <div key={k} style={{position: 'absolute', inset: -p * 60, borderRadius: 999, border: `5px solid ${EMER}`, opacity: 0.6 * (1 - p)}} /> : null; })}
              <Pill bg={EMER} size={62}>SAFE ✓</Pill>
            </div>
          </div>
          <div style={{position: 'absolute', right: 44, top: 40 + bob(3), transform: `scale(${clock})`, ...glass({borderRadius: 32, padding: '22px 30px', boxShadow: '0 14px 34px rgba(10,25,47,0.18)'}), textAlign: 'center'}}>
            <div style={{fontSize: 74}}>⏰</div><div style={{fontSize: 36, fontWeight: 800, color: NAVY}}>8:00 AM</div><div style={{fontSize: 24, fontWeight: 700, color: SLATE}}>EMPTY STOMACH</div>
          </div>
        </div>
      </div>
    );
  };

  // ---------- scene 3: 1-day photo vs 90-day movie (navy) ----------
  const s3 = () => {
    const i = 2, stamp = t >= at(i, 0.2) ? 1 - 0 : 0, stampK = seg(t, at(i, 0.2), 0.14), shake = t >= at(i, 0.2) && t < at(i, 0.2) + 0.15 ? 5 * Math.sin(t * 220) : 0;
    const shrink = easeIO(seg(t, at(i, 0.4), 0.18)), film = sp(at(i, 0.42), {damping: 14, stiffness: 120, mass: 0.8});
    const day = Math.min(90, Math.max(1, Math.round(1 + 89 * easeIO(seg(t, at(i, 0.62), 0.28)))));
    const beam = seg(t, at(i, 0.5), 0.12) < 1 ? ((t - at(i, 0.46)) * 0.9) % 1 : ((t * 0.6) % 1);
    const photoW = 780 - 480 * shrink, zoom = 1 - 0.04 * seg(t, sc[i], d(i));
    return (
      <div style={{position: 'absolute', inset: 0, transform: `scale(${zoom}) translate(${shake}px,${shake}px)`, transformOrigin: '540px 760px'}}>
        <div style={{position: 'absolute', left: 40 + 110 * (1 - shrink) + 40 * (1 - sp(sc[i] + 0.1)), top: 360 + (1 - shrink) * 150 + bob(2), width: photoW, transform: `rotate(${-6 + 2 * shrink}deg)`, background: '#fff', padding: 26, paddingBottom: 90, borderRadius: 10, boxShadow: '0 26px 60px rgba(0,0,0,0.5)'}}>
          <div style={{height: photoW * 0.8 - 40, background: 'linear-gradient(160deg,#9AA6B5,#5E6B7C)', filter: 'grayscale(1)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#fff', fontWeight: 800}}>
            <div style={{textAlign: 'center'}}><div style={{fontSize: 56 - 24 * shrink, opacity: 0.8}}>FASTING</div><div style={{fontSize: 270 - 150 * shrink, lineHeight: 1}}>98</div></div>
          </div>
          {stampK > 0 ? <div style={{position: 'absolute', left: 20, bottom: 14, transform: `rotate(-9deg) scale(${stampK < 1 ? 2.4 - 1.4 * easeOut(stampK) : 1})`, opacity: easeOut(stampK * 3)}}><Pill bg={CORAL} size={photoW > 450 ? 52 : 30} style={{borderRadius: 10}}>1-DAY PHOTO</Pill></div> : null}
        </div>
        <div style={{position: 'absolute', left: 1080 - 40 - (640 * film), top: 330 + bob(4), width: 640, height: 880, opacity: film, ...glass({background: 'linear-gradient(160deg,rgba(18,48,90,0.95),rgba(10,25,47,0.95))', border: '2px solid rgba(14,165,233,0.7)', boxShadow: '0 0 60px rgba(14,165,233,0.45), inset 0 0 0 2px rgba(14,165,233,0.4)'})}}>
          <div style={{position: 'absolute', left: 30, right: 30, top: 30, display: 'flex', gap: 14}}>{Array.from({length: 11}, (_, k) => <div key={k} style={{flex: 1, height: 26, borderRadius: 6, background: 'rgba(14,165,233,0.35)'}} />)}</div>
          <div style={{position: 'absolute', left: 0, right: 0, top: 96, textAlign: 'center', fontSize: 70, fontWeight: 800, color: '#fff', letterSpacing: -1}}>HbA1c TEST</div>
          <div style={{position: 'absolute', left: 54, right: 54, top: 220, display: 'grid', gridTemplateColumns: 'repeat(10,1fr)', gap: 8}}>
            {Array.from({length: 40}, (_, k) => { const on = k < Math.round(day / 90 * 40); return <div key={k} style={{height: 60, borderRadius: 10, background: on ? (k % 7 === 6 ? CORAL : CYAN) : 'rgba(255,255,255,0.10)', opacity: on ? 1 : 0.6, transform: on && k === Math.round(day / 90 * 40) - 1 ? 'scale(1.18)' : 'none'}} />; })}
          </div>
          <div style={{position: 'absolute', left: 0, right: 0, top: 560, textAlign: 'center', fontSize: 62, fontWeight: 800, color: CYAN}}>DAY {day}</div>
          <div style={{position: 'absolute', left: 0, right: 0, top: 690, textAlign: 'center', opacity: easeOut(seg(t, at(i, 0.78), 0.12))}}><Pill bg={CORAL} size={44}>90-DAY FULL MOVIE</Pill></div>
          <div style={{position: 'absolute', top: 200, bottom: 130, left: `${beam * 92}%`, width: 10, borderRadius: 5, background: 'linear-gradient(180deg,transparent,#7DD3FC,transparent)', boxShadow: '0 0 40px 14px rgba(125,211,252,0.7)'}} />
        </div>
      </div>
    );
  };

  // ---------- scene 4: two data panels ----------
  const s4 = () => {
    const i = 3, p1 = sp(sc[i] + 0.1), p2 = sp(at(i, 0.2), {damping: 10, stiffness: 130, mass: 0.8});
    const draw = easeOut(seg(t, at(i, 0.27), 0.3));
    const pts = [[0, 300], [70, 260], [130, 230], [185, 120], [235, 250], [300, 270], [360, 90], [415, 240], [470, 255], [540, 60], [600, 230], [660, 250], [740, 110], [800, 245]];
    const path = pts.map((p, k) => `${k ? 'L' : 'M'}${p[0] + 30} ${p[1] + 20}`).join(' ');
    const days = Math.round(90 * easeIO(seg(t, at(i, 0.3), 0.4)));
    const zoom = 1 + 0.03 * seg(t, sc[i], d(i));
    const pins = [3, 6, 9].map((k, n) => ({x: pts[k][0] + 30, y: pts[k][1] + 20, a: at(i, 0.46 + n * 0.1)}));
    return (
      <div style={{position: 'absolute', inset: 0, transform: `scale(${zoom})`, transformOrigin: '540px 760px'}}>
        <div style={{position: 'absolute', left: 65, top: 190 + (1 - p1) * 160 + bob(0), width: 950, height: 480, opacity: p1, ...glass({borderRadius: 40})}}>
          <div style={{padding: '34px 44px 0', fontSize: 40, fontWeight: 800, color: NAVY, letterSpacing: 1}}>FASTING TEST: 1 MORNING</div>
          <svg width={950} height={300} style={{position: 'absolute', left: 0, top: 130}}>
            <line x1={50} x2={900} y1={60} y2={60} stroke={CORAL} strokeWidth={4} strokeDasharray="14 12" opacity={0.7} />
            <path d={`M50 190 L${50 + 850 * seg(t, sc[i] + 0.2, 0.7)} 190`} stroke={EMER} strokeWidth={9} strokeLinecap="round" fill="none" />
            <circle cx={50 + 850 * seg(t, sc[i] + 0.2, 0.7)} cy={190} r={16 + 3 * Math.sin(t * 6)} fill={EMER} />
          </svg>
          <div style={{position: 'absolute', right: 40, top: 84}}><Pill bg="rgba(16,185,129,0.15)" color="#047857" size={30}>LOOKS NORMAL (12 HRS)</Pill></div>
        </div>
        <div style={{position: 'absolute', left: 65, top: 720 + (1 - p2) * 260 + bob(2), width: 950, height: 640, opacity: p2, ...glass({borderRadius: 40})}}>
          <div style={{padding: '34px 44px 0', fontSize: 40, fontWeight: 800, color: NAVY, letterSpacing: 1}}>HbA1c: 3 MONTHS REALITY</div>
          <svg width={950} height={500} style={{position: 'absolute', left: 30, top: 110, overflow: 'visible'}}>
            <line x1={20} x2={880} y1={170} y2={170} stroke={CORAL} strokeWidth={4} strokeDasharray="14 12" opacity={0.7} />
            <path d={path} fill="none" stroke={CORAL} strokeWidth={10} strokeLinejoin="round" strokeLinecap="round" strokeDasharray={2200} strokeDashoffset={2200 * (1 - draw)} />
            {pins.map((p, n) => { const k = sp(p.a, {damping: 8, stiffness: 200, mass: 0.5}); return t >= p.a ? <g key={n} transform={`translate(${p.x},${p.y - 40}) scale(${k})`}><circle r={46 + 8 * Math.sin(t * 7 + n)} fill={CORAL} opacity={0.18} /><rect x={-70} y={-62} width={140} height={44} rx={22} fill={CORAL} /><text x={0} y={-30} textAnchor="middle" fill="#fff" fontSize={26} fontWeight={800} fontFamily={FONT}>SPIKE!</text></g> : null; })}
          </svg>
          <div style={{position: 'absolute', right: 44, bottom: 24, fontSize: 40, fontWeight: 800, color: CORAL}}>{days} DAYS TRACKED</div>
        </div>
      </div>
    );
  };

  // ---------- scene 5: three sign cards ----------
  const s5 = () => {
    const i = 4, k = (n: number) => at(i, [0, 0.52, 0.79][n]), cards = [0, 1, 2];
    const icon = (n: number, lt: number) => {
      if (n === 0) { const lvl = 1 - 0.85 * easeIO(seg(lt, 0.3, 1.4)); return (
        <svg width={420} height={380} viewBox="0 0 420 380">
          <rect x={40} y={110} width={150} height={220} rx={22} fill="none" stroke={NAVY} strokeWidth={10} /><rect x={92} y={86} width={46} height={26} rx={6} fill={NAVY} />
          <rect x={54} y={124 + 192 * (1 - lvl)} width={122} height={192 * lvl} rx={12} fill={lvl > 0.45 ? EMER : CORAL} opacity={lvl < 0.3 ? 0.55 + 0.45 * Math.sin(lt * 12) ** 2 : 1} />
          <path d="M240 300 Q330 380 420 300 Z" fill="#E2E8F0" stroke={NAVY} strokeWidth={8} /><ellipse cx={330} cy={296} rx={92} ry={20} fill="#F8FAFC" stroke={NAVY} strokeWidth={8} />
          {[0, 1, 2].map((z) => { const p = ((lt * 0.8 + z / 3) % 1); return <text key={z} x={290 + z * 40 + p * 20} y={230 - p * 150} fontSize={44 + z * 14} fontWeight={800} fill={CYAN} opacity={1 - p} fontFamily={FONT}>Z</text>; })}
        </svg>); }
      if (n === 1) { const x = 90 + 240 * (0.5 + 0.5 * Math.sin(lt * 2.4)); return (
        <svg width={420} height={380} viewBox="0 0 420 380">
          <path d="M120 360 L120 250 Q120 200 80 180 L40 160 M300 360 L300 250 Q300 200 340 180 L380 160" fill="none" stroke={SLATE} strokeWidth={10} strokeLinecap="round" />
          <rect x={150} y={60} width={120} height={170} rx={50} fill="#E2E8F0" stroke={NAVY} strokeWidth={8} />
          <ellipse cx={210} cy={236} rx={78} ry={30} fill="#7C6A5C" opacity={0.55 + 0.25 * Math.sin(lt * 5)} />
          <g transform={`translate(${x - 120},0)`}><circle cx={210} cy={240} r={52} fill="rgba(255,255,255,0.35)" stroke={CORAL} strokeWidth={10} /><line x1={248} y1={278} x2={296} y2={330} stroke={CORAL} strokeWidth={14} strokeLinecap="round" /></g>
        </svg>); }
      const wrap = easeIO(seg(lt, 0.3, 1.2)); return (
        <svg width={420} height={380} viewBox="0 0 420 380">
          <path d="M150 40 Q110 60 120 130 Q135 190 120 250 L130 350 L290 350 L300 250 Q285 190 300 130 Q310 60 270 40 Z" fill="#E2E8F0" stroke={NAVY} strokeWidth={8} />
          <ellipse cx={210} cy={235} rx={100 + 14 * Math.sin(lt * 3)} ry={30} fill="none" stroke={CORAL} strokeWidth={14} strokeDasharray={640} strokeDashoffset={640 * (1 - wrap)} />
          <path d="M335 235 L395 235 M375 215 L395 235 L375 255" stroke={CORAL} strokeWidth={10} fill="none" strokeLinecap="round" opacity={0.5 + 0.5 * Math.sin(lt * 6) ** 2} transform={`translate(${6 * Math.sin(lt * 6)},0)`} />
        </svg>); };
    const names = ['POST-MEAL SLEEPINESS', 'DARK NECK PATCHES', 'STUBBORN BELLY FAT'];
    return (
      <div style={{position: 'absolute', inset: 0}}>
        {cards.map((n) => {
          if (t < k(n) - 0.02) return null;
          const lt = t - k(n), kin = sp(k(n)), next = n < 2 ? easeIO(seg(t, k(n + 1) - 0.05, 0.2)) : 0;
          return (
            <div key={n} style={{position: 'absolute', left: 60 + (1 - kin) * 1000 - next * 1100, top: 250 + bob(n), width: 960, height: 1000, transform: `perspective(1400px) rotateY(${(1 - kin) * -12 + 2 * Math.sin(t * 1.3)}deg) scale(${beat})`, ...glass()}}>
              <div style={{position: 'absolute', left: 44, top: 40}}><Pill bg={CORAL} size={46}>SIGN #{n + 1}</Pill></div>
              <div style={{position: 'absolute', left: 0, right: 0, top: 170, display: 'flex', justifyContent: 'center'}}><div style={{transform: 'scale(1.9)', transformOrigin: 'top center', height: 700}}>{icon(n, lt)}</div></div>
              <div style={{position: 'absolute', left: 0, right: 0, bottom: 64, textAlign: 'center', fontSize: 74, fontWeight: 800, color: NAVY, letterSpacing: -1}}>{names[n]}</div>
            </div>
          );
        })}
      </div>
    );
  };

  // ---------- scene 6: brand card + follow ----------
  const s6 = () => {
    const i = 5, shield = sp(sc[i] + 0.05), card = sp(at(i, 0.18), {damping: 12, stiffness: 130, mass: 0.8}), btn = sp(at(i, 0.5)), tap = at(i, 0.82), done = t >= tap + 0.25;
    const zoom = 1 + 0.04 * seg(t, sc[i], d(i));
    return (
      <div style={{position: 'absolute', inset: 0, transform: `scale(${zoom})`, transformOrigin: '540px 760px'}}>
        <div style={{position: 'absolute', left: 0, right: 0, top: 190, display: 'flex', justifyContent: 'center', transform: `scale(${shield}) translateY(${bob(1)}px)`}}>
          <svg width={210} height={240} viewBox="0 0 210 240"><path d="M105 10 L190 45 V120 Q190 195 105 230 Q20 195 20 120 V45 Z" fill={CYAN} opacity={0.18} stroke={CYAN} strokeWidth={8} /><path d="M65 120 L96 150 L150 86" fill="none" stroke={EMER} strokeWidth={16} strokeLinecap="round" strokeLinejoin="round" /></svg>
        </div>
        <div style={{position: 'absolute', left: 78, top: 430 + (1 - card) * 500 + bob(2), width: 924, height: 600, opacity: card, transform: `scale(${beat})`, ...glass({borderRadius: 50, boxShadow: '0 0 90px rgba(14,165,233,0.30), 0 30px 70px rgba(10,25,47,0.18)'})}}>
          <div style={{position: 'absolute', left: 82, top: 36, width: 760, height: 330, borderRadius: 28, overflow: 'hidden', background: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
            <Img src={staticFile(logo)} style={{maxWidth: 740, maxHeight: 300, width: 'auto', height: 'auto', objectFit: 'contain'}} />
            <div style={{position: 'absolute', top: 0, bottom: 0, left: `${(((t - at(i, 0.3)) * 0.7) % 1.5 - 0.25) * 100}%`, width: '16%', background: 'linear-gradient(100deg,transparent,rgba(255,255,255,0.8),transparent)', transform: 'skewX(-18deg)'}} />
          </div>
          <div style={{position: 'absolute', left: 0, right: 0, top: 392, textAlign: 'center', fontSize: 66, fontWeight: 800, color: NAVY, letterSpacing: -1}}>INTEGRITY HOSPITAL</div>
          <div style={{position: 'absolute', left: 0, right: 0, top: 486, textAlign: 'center', fontSize: 34, fontWeight: 600, color: SLATE}}>Doctor-Backed Health Facts • Real Prevention</div>
        </div>
        <div style={{position: 'absolute', left: 0, right: 0, top: 1110 + (1 - btn) * 140, textAlign: 'center', opacity: btn}}>
          <div style={{position: 'relative', display: 'inline-block', transform: `scale(${done ? 1 + 0.08 * Math.max(0, 1 - (t - tap - 0.25) * 4) : 1})`}}>
            <Pill bg={done ? EMER : CORAL} size={50} style={{boxShadow: '0 14px 34px rgba(255,90,95,0.35)'}}>{done ? '✓ FOLLOWING' : '+ FOLLOW INTEGRITY HOSPITAL'}</Pill>
            {t >= tap - 0.1 && t < tap + 0.5 ? <div style={{position: 'absolute', left: '62%', top: '50%', width: 90 * easeOut(seg(t, tap, 0.45)), height: 90 * easeOut(seg(t, tap, 0.45)), marginLeft: -45 * easeOut(seg(t, tap, 0.45)), marginTop: -45 * easeOut(seg(t, tap, 0.45)), borderRadius: 999, border: '5px solid rgba(255,255,255,0.9)', opacity: 1 - seg(t, tap, 0.45)}} /> : null}
          </div>
        </div>
      </div>
    );
  };

  // ---------- compose with transitions ----------
  const scenes = [s1, s2, s3, s4, s5, s6];
  const dark = (i: number) => i === 2;
  const wrapT = (i: number) => {
    const k = easeOut(seg(t, sc[i], i === 2 ? 0.22 : 0.2)), out = i < 5 ? easeIO(seg(t, sc[i + 1], 0.2)) : 0;
    if (i === 0) return {opacity: 1 - out * 0.4, transform: `translateX(${-out * 120}px)`};
    if (i === 1) return {transform: `translateX(${(1 - k) * 1080}px)`};
    if (i === 2) return {clipPath: `circle(${k * 1500}px at 540px 780px)`};
    if (i === 3) return {transform: `translateY(${(1 - k) * 1920}px)`, opacity: 1 - out * 0.3};
    if (i === 4) return {transform: `scale(${1.15 - 0.15 * k})`, opacity: k};
    return {transform: `scale(${1.1 - 0.1 * k})`, opacity: k};
  };
  const visible = (i: number) => t >= sc[i] - 0.001 && t < (i < 5 ? sc[i + 1] + 0.25 : sc[6] + 1);
  const isDarkNow = dark(cur);
  const cap = caps.find((c) => t >= c.s - 0.02 && t < c.e + 0.18);
  const capLayer = cap ? (
    <div style={{position: 'absolute', left: 0, right: 0, top: 1402, height: 172, display: 'flex', justifyContent: 'center', alignItems: 'center'}}>
      <div style={{display: 'flex', gap: 16, alignItems: 'center', background: isDarkNow ? 'rgba(22,38,64,0.94)' : 'rgba(255,255,255,0.98)', boxShadow: '0 12px 34px rgba(10,25,47,0.22)', padding: '16px 44px', borderRadius: 999}}>
        {cap.words.map((w, i) => {
          const k = w.key ? spring({frame: Math.max(0, (t - w.t) * fps), fps, config: {damping: 10, stiffness: 220, mass: 0.5}}) : 0;
          return <span key={i} style={{fontWeight: w.key ? 800 : 700, fontSize: 70, lineHeight: 1.1, color: w.key ? '#fff' : (isDarkNow ? '#fff' : NAVY), background: w.key ? CORAL : 'transparent', padding: w.key ? '2px 22px' : 0, borderRadius: 999, transform: `scale(${w.key ? 1 + 0.08 * Math.min(1, k) : 1})`}}>{w.w}</span>;
        })}
      </div>
    </div>
  ) : null;

  return (
    <AbsoluteFill style={{background: ICE, overflow: 'hidden'}}>
      <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, transform: `scale(${S})`, transformOrigin: '0 0', fontFamily: FONT, overflow: 'hidden', background: ICE}}>
        {scenes.map((fn, i) => visible(i) ? <div key={i} style={{position: 'absolute', inset: 0, overflow: 'hidden', ...wrapT(i)}}><Bg t={t} dark={dark(i)} />{fn()}</div> : null)}
        {capLayer}
      </div>
    </AbsoluteFill>
  );
};
