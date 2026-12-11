// Template 'sugartrap': "No Added Sugar label trap" Hinglish reel (9:16, 8 scenes). Pure Remotion vector, Swiss editorial glass look.
// Palette locked: alabaster #F4F7FA, obsidian #0B132B, crimson #E63946, ice cyan #38BDF8 (no gold/yellow/orange).
// Zones (1080x1920 design space): hero y 154..1363, subtitle dock y 1402..1594, bottom buffer free. Scene starts come from props.sc (8 starts + end).
import React from 'react';
import {AbsoluteFill, Img, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {loadFont} from '@remotion/google-fonts/PlusJakartaSans';

const {fontFamily: FONT} = loadFont('normal', {weights: ['600', '700', '800']});
const OBS = '#0B132B', ALA = '#F4F7FA', MIST = '#E6ECF2', RED = '#E63946', CY = '#38BDF8', SLATE = '#475569', STEEL = '#1E293B';
const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
const easeOut = (x: number) => 1 - Math.pow(1 - clamp01(x), 3);
const easeIO = (x: number) => { const k = clamp01(x); return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; };
const seg = (t: number, a: number, d: number) => clamp01((t - a) / d);
const BEAT = 60 / 116;

export type STCap = {s: number; e: number; words: {w: string; key: boolean; t: number}[]};
type P = {caps?: STCap[]; sc?: number[]; logo?: string};

const glass = (extra: React.CSSProperties = {}): React.CSSProperties => ({
  background: 'linear-gradient(160deg, rgba(255,255,255,0.97), rgba(230,236,242,0.9))', border: '2px solid rgba(255,255,255,0.95)', borderRadius: 40,
  boxShadow: '0 28px 64px rgba(11,19,43,0.16), inset 0 0 0 1.5px rgba(56,189,248,0.32)', ...extra,
});

const Bg: React.FC<{t: number; dark: boolean; split?: boolean}> = ({t, dark, split}) => {
  const off = (t * 6) % 60;
  const line = dark ? 'rgba(56,189,248,0.16)' : 'rgba(11,19,43,0.06)';
  return (
    <AbsoluteFill style={{background: dark ? `radial-gradient(circle at 50% 35%, #14234a 0%, ${OBS} 72%)` : `linear-gradient(180deg,#FFFFFF 0%,${ALA} 60%,${MIST} 100%)`}}>
      {split ? null : <div style={{position: 'absolute', inset: 0, backgroundImage: `linear-gradient(${line} 1px, transparent 1px), linear-gradient(90deg, ${line} 1px, transparent 1px)`, backgroundSize: '60px 60px', backgroundPosition: `${off}px ${off}px`}} />}
      {Array.from({length: 14}, (_, k) => { const sp = 0.4 + (k % 5) * 0.18, y = 1920 - ((t * 40 * sp + k * 170) % 1920); return <div key={k} style={{position: 'absolute', left: (k * 211) % 1060, top: y, width: 8 + (k % 3) * 5, height: 8 + (k % 3) * 5, borderRadius: 99, background: dark ? 'rgba(56,189,248,0.35)' : 'rgba(255,255,255,0.9)', filter: 'blur(1.5px)'}} />; })}
    </AbsoluteFill>
  );
};

const Pill: React.FC<{children: React.ReactNode; bg: string; color?: string; size?: number; style?: React.CSSProperties}> = ({children, bg, color = '#fff', size = 40, style}) => (
  <div style={{display: 'inline-block', background: bg, color, fontWeight: 800, fontSize: size, letterSpacing: 1, padding: `${size * 0.22}px ${size * 0.6}px`, borderRadius: 14, ...style}}>{children}</div>
);

// foil snack pack (front or back), 520x760 design box
const Pack: React.FC<{back?: boolean; w?: number; hl?: boolean}> = ({back, w = 520, hl}) => (
  <svg width={w} height={w * 1.46} viewBox="0 0 520 760" style={{overflow: 'visible'}}>
    <defs><linearGradient id={`foil${back ? 'b' : 'f'}`} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#FFFFFF" /><stop offset="0.5" stopColor="#E3E9F0" /><stop offset="1" stopColor="#C5CFDB" /></linearGradient></defs>
    <path d="M40 40 L480 40 L486 120 L470 380 L486 640 L480 720 L40 720 L34 640 L50 380 L34 120 Z" fill={`url(#foil${back ? 'b' : 'f'})`} stroke="#AAB6C4" strokeWidth={3} />
    {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12].map((k) => <line key={k} x1={40 + k * 36} y1={40} x2={44 + k * 36} y2={86} stroke="#9AA8B8" strokeWidth={3} opacity={0.5} />)}
    {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12].map((k) => <line key={k} x1={40 + k * 36} y1={680} x2={44 + k * 36} y2={720} stroke="#9AA8B8" strokeWidth={3} opacity={0.5} />)}
    {back ? (
      <g>
        <text x={260} y={150} textAnchor="middle" fontFamily={FONT} fontWeight={800} fontSize={34} fill={STEEL}>NUTRITION FACTS</text>
        {Array.from({length: 11}, (_, k) => <rect key={k} x={80} y={190 + k * 38} width={[340, 280, 360, 300, 330, 260, 350, 290, 320, 270, 340][k]} height={14} rx={7} fill="#94A3B8" opacity={0.7} />)}
        <text x={260} y={640} textAnchor="middle" fontFamily={FONT} fontWeight={700} fontSize={26} fill={hl ? RED : STEEL}>INGREDIENTS:</text>
      </g>
    ) : (
      <g>
        <text x={260} y={300} textAnchor="middle" fontFamily={FONT} fontWeight={800} fontSize={150} fill={STEEL} letterSpacing={-6}>0%</text>
        <text x={260} y={400} textAnchor="middle" fontFamily={FONT} fontWeight={800} fontSize={82} fill={STEEL}>ADDED</text>
        <text x={260} y={486} textAnchor="middle" fontFamily={FONT} fontWeight={800} fontSize={82} fill={STEEL}>SUGAR</text>
      </g>
    )}
  </svg>
);

export const SugarTrap: React.FC<P> = ({caps = [], sc = [0, 4, 9, 15, 20, 25.5, 31.5, 35.5, 40], logo = 'assets/library/logos/integrity.png'}) => {
  const frame = useCurrentFrame();
  const {fps, width: VW} = useVideoConfig();
  const S = VW / 1080;
  const t = frame / fps;
  const sp = (a: number, cfg: any = {damping: 12, stiffness: 150, mass: 0.7}) => spring({frame: Math.max(0, (t - a) * fps), fps, config: cfg});
  const cur = t >= sc[8] ? 7 : Math.max(0, sc.findIndex((s, i) => i < 8 && t >= s && t < sc[i + 1]));
  const d = (i: number) => sc[i + 1] - sc[i];
  const at = (i: number, f: number) => sc[i] + f * d(i);
  const beat = 1 + 0.02 * Math.max(0, Math.cos((t % BEAT) / BEAT * Math.PI * 2)) ** 3;
  const bob = (k = 0) => 7 * Math.sin(t * 2.85 + k);
  const sweepX = (k = 0) => ((t * 0.7 + k) % 1.5) - 0.25;
  const Sheen = ({k = 0}: {k?: number}) => <div style={{position: 'absolute', top: 0, bottom: 0, left: `${sweepX(k) * 100}%`, width: '14%', background: 'linear-gradient(100deg,transparent,rgba(255,255,255,0.75),transparent)', transform: 'skewX(-18deg)', pointerEvents: 'none'}} />;

  const s1 = () => {
    const i = 0, up = sp(sc[i] + 0.05, {damping: 13, stiffness: 120, mass: 0.9}), circ = easeOut(seg(t, at(i, 0.35), 0.2)), tag = sp(at(i, 0.58), {damping: 9, stiffness: 190, mass: 0.6});
    const shake = t >= at(i, 0.58) && t < at(i, 0.58) + 0.12 ? 2.5 * Math.sin(t * 240) : 0;
    const push = 1 + 0.06 * seg(t, sc[i], d(i));
    return (
      <div style={{position: 'absolute', inset: 0, transform: `scale(${push}) rotate(${-1.5 * seg(t, sc[i], d(i))}deg) translate(${shake}px,${shake}px)`, transformOrigin: '540px 760px'}}>
        <div style={{position: 'absolute', left: 130, top: 190 + (1 - up) * 900 + bob(0) - (t > at(i, 0.8) ? 6 * seg(t, at(i, 0.8), 0.2) : 0), transform: `rotate(-14deg) scale(${beat})`, filter: 'drop-shadow(0 40px 40px rgba(11,19,43,0.25))'}}>
          <Pack w={820} />
          <svg width={820} height={1200} viewBox="0 0 520 760" style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
            <ellipse cx={260} cy={360} rx={215} ry={190} fill="none" stroke={RED} strokeWidth={13} strokeLinecap="round" strokeDasharray={1400} strokeDashoffset={1400 * (1 - circ)} transform="rotate(-8 260 360)" />
          </svg>
          <div style={{position: 'absolute', right: -50, top: 30, transform: `rotate(6deg) scale(${tag})`}}><Pill bg={RED} size={46}>LABEL TRAP</Pill></div>
        </div>
      </div>
    );
  };

  const s2 = () => {
    const i = 1, fr = sp(sc[i] + 0.05), ang = -2.5 + 5 * seg(t, sc[i], d(i));
    const pills = ['HEALTHY', 'ZERO SUGAR', 'FIT CHOICE'], pa = [0.16, 0.3, 0.44];
    const beam = ((t - at(i, 0.5)) / (d(i) * 0.3)); const by = t < at(i, 0.5) ? -1 : (beam < 1 ? beam : 2 - beam);
    return (
      <div style={{position: 'absolute', inset: 0}}>
        <div style={{position: 'absolute', left: 65, top: 200 + bob(1), width: 950, height: 1100, opacity: fr, transform: `perspective(1500px) rotateY(${ang}deg) scale(${0.92 + 0.08 * fr})`, ...glass({borderRadius: 30})}}>
          {[[26, 26, 1, 1], [900, 26, -1, 1], [26, 1050, 1, -1], [900, 1050, -1, -1]].map((c, k) => <div key={k} style={{position: 'absolute', left: c[0] - 0, top: c[1] - 0, width: 44, height: 44, borderLeft: c[2] === 1 ? `6px solid ${SLATE}` : 'none', borderRight: c[2] === -1 ? `6px solid ${SLATE}` : 'none', borderTop: c[3] === 1 ? `6px solid ${SLATE}` : 'none', borderBottom: c[3] === -1 ? `6px solid ${SLATE}` : 'none'}} />)}
          {pills.map((p, k) => { const a = sp(at(i, pa[k]), {damping: 10, stiffness: 190, mass: 0.6}); return (
            <div key={k} style={{position: 'absolute', left: 120, right: 120, top: 150 + k * 290 + 6 * Math.sin(t * 2.5 + k), height: 220, borderRadius: 30, background: 'linear-gradient(160deg,#FFFFFF,#E3E9F0)', boxShadow: '0 16px 30px rgba(11,19,43,0.18), inset 0 -6px 0 rgba(11,19,43,0.05)', border: '2px solid #fff', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 84, fontWeight: 800, color: OBS, letterSpacing: -1, transform: `scale(${a})`, opacity: a}}>{p}</div>
          ); })}
          {by >= 0 && by <= 1.2 ? <div style={{position: 'absolute', left: 0, right: 0, top: 60 + by * 960, height: 10, background: `linear-gradient(90deg,transparent,${CY},transparent)`, boxShadow: `0 0 50px 16px rgba(56,189,248,0.55)`}} /> : null}
          <Sheen k={0.1} />
        </div>
      </div>
    );
  };

  const s3 = () => {
    const i = 2, spin = easeIO(seg(t, sc[i] - 0.1, 0.9)), pk = 1 - spin;
    const lx = 200 + 240 * easeOut(seg(t, at(i, 0.18), 0.28)), ly = 330 + 360 * easeOut(seg(t, at(i, 0.18), 0.28)) + 6 * Math.sin(t * 2.2);
    const focus = easeOut(seg(t, at(i, 0.74), 0.08)), stamp = seg(t, at(i, 0.88), 0.06);
    const zoom = 1 + 0.05 * seg(t, sc[i], d(i));
    return (
      <div style={{position: 'absolute', inset: 0, transform: `scale(${zoom})`, transformOrigin: '540px 760px'}}>
        <div style={{position: 'absolute', left: 200, top: 190 + bob(2), transform: `perspective(1600px) rotateY(${pk * 180}deg) rotate(${14 * spin}deg)`, filter: 'drop-shadow(0 40px 40px rgba(0,0,0,0.5))'}}>
          <Pack w={700} back hl={focus > 0.5} />
        </div>
        <svg width={1080} height={1363} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
          <g opacity={0.5} stroke={CY} strokeWidth={3} fill="none"><circle cx={150} cy={330} r={46} /><line x1={80} x2={220} y1={330} y2={330} /><line x1={150} x2={150} y1={260} y2={400} /></g>
        </svg>
        <div style={{position: 'absolute', left: lx - 50, top: ly - 50, width: 560, height: 560, opacity: spin > 0.7 ? 1 : 0}}>
          <div style={{position: 'absolute', left: 40, top: 40, width: 440, height: 440, borderRadius: 220, background: 'rgba(255,255,255,0.14)', backdropFilter: 'blur(1px)', border: '16px solid #9AA8B8', boxShadow: `inset 0 0 40px rgba(56,189,248,0.45), 0 0 0 4px ${CY}`, overflow: 'hidden', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
            <div style={{transform: `scale(${1 + 0.2 * focus})`, textAlign: 'center', fontWeight: 800, fontSize: 42, color: focus > 0.5 ? RED : 'rgba(255,255,255,0.6)', letterSpacing: -1}}>MALTODEXTRIN</div>
          </div>
          <div style={{position: 'absolute', left: 430, top: 400, width: 22, height: 190, borderRadius: 11, background: 'linear-gradient(90deg,#CBD5E1,#64748B)', transform: 'rotate(-42deg)', transformOrigin: '11px 0'}} />
        </div>
        {stamp > 0 ? <div style={{position: 'absolute', left: 150, top: 880, transform: `rotate(-10deg) scale(${stamp < 1 ? 2.2 - 1.2 * easeOut(stamp) : 1})`, opacity: easeOut(stamp * 3)}}><Pill bg="transparent" color={RED} size={64} style={{border: `8px double ${RED}`, background: 'rgba(11,19,43,0.55)'}}>HIDDEN SUGAR</Pill></div> : null}
      </div>
    );
  };

  const s4 = () => {
    const i = 3, ax = easeOut(seg(t, at(i, 0.0), 0.16)), b1 = easeOut(seg(t, at(i, 0.16), 0.28)), b2 = easeOut(seg(t, at(i, 0.44), 0.28)), call = sp(at(i, 0.74), {damping: 9, stiffness: 190, mass: 0.6});
    const H = 760, base = 1180, rise = 1 - 0.04 * seg(t, sc[i], d(i));
    const v1 = Math.round(65 * b1), v2 = Math.round(105 * b2);
    return (
      <div style={{position: 'absolute', inset: 0, transform: `translateY(${(1 - rise) * 200}px)`}}>
        <svg width={1080} height={1363} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
          <line x1={90} y1={base} x2={90 + 900 * ax} y2={base} stroke={SLATE} strokeWidth={5} /><line x1={90} y1={base} x2={90} y2={base - H * ax - 40} stroke={SLATE} strokeWidth={5} />
          {[0.43, 0.66].map((f, k) => <line key={k} x1={90} y1={base - H * f} x2={90 + 900 * ax} y2={base - H * f} stroke={SLATE} strokeWidth={3} strokeDasharray="16 12" opacity={0.6} />)}
          <rect x={210} y={base - 330 * b1} width={260} height={330 * b1} rx={14} fill="url(#g1)" stroke={STEEL} strokeWidth={3} />
          <rect x={600} y={base - 640 * b2} width={260} height={640 * b2} rx={14} fill="url(#g2)" stroke="#B91C2D" strokeWidth={3} />
          <defs><linearGradient id="g1" x1="0" x2="1"><stop offset="0" stopColor="#3B4B6B" /><stop offset="1" stopColor={OBS} /></linearGradient><linearGradient id="g2" x1="0" x2="1"><stop offset="0" stopColor="#F87171" /><stop offset="1" stopColor={RED} /></linearGradient></defs>
          {b2 > 0.3 ? <path d={`M340 ${base - 350} Q420 ${base - 700} 640 ${base - 640 * b2 - 30}`} fill="none" stroke={CY} strokeWidth={8} strokeLinecap="round" strokeDasharray={800} strokeDashoffset={800 * (1 - b2)} /> : null}
          <text x={340} y={base + 70} textAnchor="middle" fontFamily={FONT} fontWeight={800} fontSize={34} fill={OBS}>TABLE SUGAR</text>
          <text x={340} y={base + 118} textAnchor="middle" fontFamily={FONT} fontWeight={700} fontSize={40} fill={SLATE}>GI {v1}</text>
          <text x={730} y={base + 70} textAnchor="middle" fontFamily={FONT} fontWeight={800} fontSize={34} fill={OBS}>MALTODEXTRIN</text>
          <text x={730} y={base + 118} textAnchor="middle" fontFamily={FONT} fontWeight={700} fontSize={40} fill={RED}>GI {v2}+</text>
        </svg>
        <div style={{position: 'absolute', left: 520, top: base - 640 - 120, transform: `scale(${call})`, background: '#fff', borderRadius: 16, padding: '14px 30px', fontSize: 46, fontWeight: 800, color: RED, boxShadow: '0 14px 30px rgba(11,19,43,0.22)'}}>HIGHER SPIKE!</div>
      </div>
    );
  };

  const s5 = () => {
    const i = 4, top = sp(sc[i] + 0.05), beam = easeOut(seg(t, at(i, 0.3), 0.14)), low = sp(at(i, 0.5)), stamp = seg(t, at(i, 0.9), 0.06);
    const m = seg(t, at(i, 0.78), 0.1), valTxt = t < at(i, 0.78) ? '0.49g' : m < 0.5 ? '0.2g' : '0g';
    const tilt = 2 - 3 * seg(t, sc[i], d(i));
    return (
      <div style={{position: 'absolute', inset: 0, transform: `perspective(1600px) rotateX(${tilt}deg)`}}>
        <div style={{position: 'absolute', left: 90, top: 190 + (1 - top) * 400 + bob(0), width: 900, height: 360, opacity: top, ...glass()}}>
          <div style={{position: 'absolute', left: 0, right: 0, top: 54, textAlign: 'center', fontSize: 150, fontWeight: 800, color: OBS, letterSpacing: -4}}>0.49g</div>
          <div style={{position: 'absolute', left: 0, right: 0, top: 250, textAlign: 'center', fontSize: 44, fontWeight: 700, color: SLATE, letterSpacing: 3}}>PER SERVING</div>
          <Sheen k={0.3} />
        </div>
        <div style={{position: 'absolute', left: 160, top: 560, width: 760, height: 16 + 4 * Math.sin(t * 6), borderRadius: 10, background: `linear-gradient(90deg,transparent,${CY},transparent)`, boxShadow: '0 0 40px 10px rgba(56,189,248,0.5)', opacity: beam}} />
        <div style={{position: 'absolute', left: 260, top: 580, width: 560, height: 200 * beam, background: 'linear-gradient(180deg,rgba(56,189,248,0.35),transparent)', clipPath: 'polygon(0 0,100% 0,88% 100%,12% 100%)'}} />
        <div style={{position: 'absolute', left: 90, top: 800 + (1 - low) * 300 + bob(2), width: 900, height: 420, opacity: low, ...glass()}}>
          <div style={{position: 'absolute', left: 54, top: 40, fontSize: 46, fontWeight: 700, color: SLATE, letterSpacing: 3}}>LABELED:</div>
          <div style={{position: 'absolute', left: 54, top: 110, fontSize: 210, fontWeight: 800, color: OBS, letterSpacing: -6}}>{valTxt}</div>
          {stamp > 0 ? <div style={{position: 'absolute', right: 30, bottom: 40, transform: `rotate(-8deg) scale(${stamp < 1 ? 2.2 - 1.2 * easeOut(stamp) : 1})`, opacity: easeOut(stamp * 3)}}><Pill bg="rgba(255,255,255,0.9)" color={RED} size={46} style={{border: `7px double ${RED}`}}>ROUNDING LOOPHOLE</Pill></div> : null}
        </div>
      </div>
    );
  };

  const s6 = () => {
    const i = 5, names = ['MALTODEXTRIN', 'LIQUID GLUCOSE', 'FRUIT CONCENTRATE'], st = [0.02, 0.5, 0.68], push = 1 + 0.045 * seg(t, sc[i], d(i));
    return (
      <div style={{position: 'absolute', inset: 0, transform: `scale(${push})`, transformOrigin: '540px 760px'}}>
        {names.map((nm, n) => {
          const k = sp(at(i, st[n])), glow = seg(t, at(i, st[n]), 0.3) < 1 ? 1 : 0.35;
          return (
            <div key={n} style={{position: 'absolute', left: 60 + (1 - k) * 1000, top: 190 + n * 385 + 4 * Math.sin(t * 2.4 + n), width: 960, height: 340, opacity: k > 0 ? 1 : 0, ...glass()}}>
              <div style={{position: 'absolute', left: 0, right: 0, bottom: -4, height: 8, borderRadius: 4, background: `linear-gradient(90deg,transparent,${CY},transparent)`, opacity: glow}} />
              <div style={{position: 'absolute', left: 50, top: 36}}><Pill bg={RED} size={44} style={{borderRadius: 999}}>0{n + 1}</Pill></div>
              <div style={{position: 'absolute', left: 50, top: 150, fontSize: n === 2 ? 64 : n === 1 ? 72 : 80, fontWeight: 800, color: OBS, letterSpacing: -2}}>{nm}</div>
              <svg width={220} height={260} viewBox="0 0 220 260" style={{position: 'absolute', right: 30, top: 40}}>
                {n === 0 ? <g><path d="M70 30 L70 100 L30 220 Q25 240 50 240 L170 240 Q195 240 190 220 L150 100 L150 30 Z" fill="rgba(56,189,248,0.12)" stroke={STEEL} strokeWidth={8} /><rect x={55} y={22} width={110} height={16} rx={6} fill={STEEL} /><path d={`M52 ${170 + 6 * Math.sin(t * 4)} Q110 ${150 + 8 * Math.sin(t * 4 + 1)} 168 ${170 + 6 * Math.sin(t * 4)} L188 222 Q192 232 175 232 L45 232 Q28 232 32 222 Z`} fill={CY} opacity={0.6} /></g> : null}
                {n === 1 ? <g><path d="M90 30 L90 90 L25 215 Q18 240 48 240 L172 240 Q202 240 195 215 L130 90 L130 30 Z" fill="rgba(56,189,248,0.12)" stroke={STEEL} strokeWidth={8} /><rect x={78} y={22} width={64} height={16} rx={6} fill={STEEL} /><path d={`M52 ${176 + 5 * Math.sin(t * 5)} Q110 ${158 + 7 * Math.sin(t * 5 + 1)} 168 ${176 + 5 * Math.sin(t * 5)} L186 222 Q190 232 172 232 L48 232 Q30 232 34 222 Z`} fill={CY} opacity={0.65} /></g> : null}
                {n === 2 ? <g><path d="M110 20 Q40 120 40 170 Q40 240 110 240 Q180 240 180 170 Q180 120 110 20 Z" fill="rgba(56,189,248,0.14)" stroke={STEEL} strokeWidth={8} /><path d="M110 120 Q150 100 175 70 Q140 70 110 100 Z" fill={STEEL} opacity={0.8} /></g> : null}
              </svg>
              <Sheen k={0.2 * n} />
            </div>
          );
        })}
      </div>
    );
  };

  const s7 = () => {
    const i = 6, split = easeIO(seg(t, sc[i], 0.35)), right = sp(at(i, 0.3)), chk = easeOut(seg(t, at(i, 0.78), 0.14));
    const scan = 0.5 + 0.5 * Math.sin((t - at(i, 0.3)) * 2.2);
    return (
      <div style={{position: 'absolute', inset: 0}}>
        <div style={{position: 'absolute', left: 0, top: 0, width: 540, height: 1920, background: MIST}} />
        <div style={{position: 'absolute', left: 540, top: 0, width: 540, height: 1920, background: `radial-gradient(circle at 50% 35%, #14234a, ${OBS} 75%)`, clipPath: `inset(0 0 ${(1 - split) * 100}% 0)`}} />
        <div style={{position: 'absolute', left: 30, right: 570, top: 200, textAlign: 'center', opacity: split, color: OBS}}><div style={{fontSize: 52, fontWeight: 800}}>FRONT PACK</div><div style={{fontSize: 34, fontWeight: 600, color: SLATE}}>MARKETING</div></div>
        <div style={{position: 'absolute', left: 90, top: 400 + bob(0), opacity: 0.72 * split}}>
          <svg width={380} height={560} viewBox="0 0 520 760"><path d="M40 40 L480 40 L486 120 L470 380 L486 640 L480 720 L40 720 L34 640 L50 380 L34 120 Z" fill="#F1F5F9" stroke="#AAB6C4" strokeWidth={4} /><text x={260} y={330} textAnchor="middle" fontFamily={FONT} fontWeight={800} fontSize={98} fill={STEEL}>ZERO</text><text x={260} y={430} textAnchor="middle" fontFamily={FONT} fontWeight={800} fontSize={98} fill={STEEL}>SUGAR</text><text x={260} y={500} textAnchor="middle" fontFamily={FONT} fontWeight={700} fontSize={44} fill={SLATE}>• NATURAL •</text></svg>
        </div>
        <div style={{position: 'absolute', left: 570, right: 30, top: 200, textAlign: 'center', opacity: right, color: '#fff'}}><div style={{fontSize: 52, fontWeight: 800}}>BACK LABEL</div><div style={{fontSize: 34, fontWeight: 600, color: CY}}>REALITY</div></div>
        <div style={{position: 'absolute', left: 600, top: 400 + bob(2), opacity: right, transform: `translateX(${(1 - right) * 300}px)`}}>
          <svg width={380} height={560} viewBox="0 0 520 760"><path d="M40 40 L480 40 L486 120 L470 380 L486 640 L480 720 L40 720 L34 640 L50 380 L34 120 Z" fill="rgba(56,189,248,0.07)" stroke={CY} strokeWidth={4} />{Array.from({length: 12}, (_, k) => <rect key={k} x={80} y={140 + k * 44} width={[330, 250, 350, 290, 320, 260, 340, 270, 310, 240, 330, 280][k]} height={12} rx={6} fill={k === 5 ? RED : '#64748B'} opacity={0.85} />)}</svg>
          <div style={{position: 'absolute', left: 40 + 220 * scan, top: 160 + 300 * scan, width: 150, height: 150, borderRadius: 75, border: '10px solid #9AA8B8', background: 'rgba(255,255,255,0.12)', boxShadow: `0 0 0 3px ${CY}`}} />
          <div style={{position: 'absolute', left: 120, top: -10, opacity: chk, transform: `scale(${0.6 + 0.4 * chk})`}}><svg width={150} height={150}><circle cx={75} cy={75} r={62} fill="none" stroke={CY} strokeWidth={8} /><path d="M45 78 L68 100 L108 52" fill="none" stroke={CY} strokeWidth={12} strokeLinecap="round" strokeLinejoin="round" /></svg></div>
        </div>
      </div>
    );
  };

  const s8 = () => {
    const i = 7, card = sp(at(i, 0.14), {damping: 12, stiffness: 130, mass: 0.8}), btn = sp(at(i, 0.55)), tap = at(i, 0.85), p = seg(t, tap, 0.4);
    const ex = -((t * 140) % 540), ecg = 'M0 60 L120 60 L150 60 L170 20 L195 100 L215 60 L330 60 L360 60 L380 30 L405 90 L425 60 L540 60';
    return (
      <div style={{position: 'absolute', inset: 0, opacity: 1 - 0.9 * seg(t, sc[8] - 0.35, 0.35)}}>
        <svg width={1080} height={160} style={{position: 'absolute', left: 0, top: 620, opacity: 0.8}}><g transform={`translate(${ex},0)`}>{[0, 1, 2, 3].map((k) => <path key={k} d={ecg} transform={`translate(${k * 540},0)`} fill="none" stroke={CY} strokeWidth={5} strokeLinejoin="round" />)}</g></svg>
        <div style={{position: 'absolute', left: 90, top: 330 + (1 - card) * 500 + 4 * Math.sin(t * 2.4), width: 900, height: 700, opacity: card, transform: `scale(${beat})`, ...glass({borderRadius: 46})}}>
          <div style={{position: 'absolute', left: 90, top: 50, width: 720, height: 320, borderRadius: 26, overflow: 'hidden', background: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
            <Img src={staticFile(logo)} style={{width: 680, height: 'auto'}} />
            <Sheen k={0.4} />
          </div>
          <div style={{position: 'absolute', left: 0, right: 0, top: 410, textAlign: 'center', fontSize: 70, fontWeight: 800, color: OBS, letterSpacing: -1}}>INTEGRITY HOSPITAL</div>
          <div style={{position: 'absolute', left: 0, right: 0, top: 506, textAlign: 'center', fontSize: 36, fontWeight: 600, color: SLATE}}>Science-Backed Health Awareness</div>
        </div>
        <div style={{position: 'absolute', left: 0, right: 0, top: 1120 + (1 - btn) * 140, textAlign: 'center', opacity: btn}}>
          <div style={{position: 'relative', display: 'inline-block'}}>
            <Pill bg={OBS} size={46} style={{borderRadius: 999}}>+ FOLLOW INTEGRITY HOSPITAL</Pill>
            <div style={{position: 'absolute', right: -6, top: -6, width: 26, height: 26, borderRadius: 13, background: RED, transform: `scale(${1 + 0.25 * Math.sin(t * 7)})`}} />
            {p > 0 && p < 1 ? <div style={{position: 'absolute', left: '60%', top: '50%', width: 600 * p, height: 600 * p, marginLeft: -300 * p, marginTop: -300 * p, borderRadius: 999, border: `5px solid ${CY}`, opacity: 0.8 * (1 - p)}} /> : null}
          </div>
        </div>
      </div>
    );
  };

  const scenes = [s1, s2, s3, s4, s5, s6, s7, s8];
  const dark = (i: number) => i === 2;
  const wrapT = (i: number) => {
    const k = easeOut(seg(t, sc[i], 0.22));
    if (i === 0) return {};
    if (i === 1) return {transform: `translateX(${(1 - k) * 1080}px)`};
    if (i === 2) return {clipPath: `circle(${k * 1600}px at 540px 780px)`};
    if (i === 3) return {clipPath: `inset(0 0 ${(1 - k) * 100}% 0)`};
    if (i === 4) return {transform: `translateX(${(1 - k) * -1080}px)`};
    if (i === 5) return {transform: `translateX(${(1 - k) * 1080}px)`};
    if (i === 6) return {clipPath: `inset(${(1 - k) * 50}% 0 ${(1 - k) * 50}% 0)`};
    return {opacity: k, transform: `scale(${1.08 - 0.08 * k})`};
  };
  const visible = (i: number) => t >= sc[i] - 0.001 && t < (i < 7 ? sc[i + 1] + 0.25 : sc[8] + 1);
  const darkNow = cur === 2 || (cur === 6 && false);
  const cap = caps.find((c) => t >= c.s - 0.02 && t < c.e + 0.18);
  const capLayer = cap ? (
    <div style={{position: 'absolute', left: 65, right: 65, top: 1402, height: 192, display: 'flex', justifyContent: 'center', alignItems: 'center'}}>
      <div style={{display: 'flex', gap: 26, alignItems: 'center', justifyContent: 'center', width: 950, height: 150, background: darkNow ? 'rgba(11,19,43,0.82)' : 'rgba(255,255,255,0.97)', border: darkNow ? '1.5px solid rgba(255,255,255,0.35)' : '1.5px solid #fff', borderRadius: 24, boxShadow: '0 14px 34px rgba(11,19,43,0.2)'}}>
        {cap.words.map((w, i) => {
          const k = w.key ? spring({frame: Math.max(0, (t - w.t) * fps), fps, config: {damping: 12, stiffness: 200, mass: 0.6}}) : 0;
          return <span key={i} style={{fontWeight: w.key ? 800 : 600, fontSize: 68, lineHeight: 1.1, color: w.key ? RED : (darkNow ? '#fff' : OBS), transform: `scale(${w.key ? 1 + 0.06 * Math.min(1, k) : 1})`, textShadow: darkNow && w.key ? '0 0 20px rgba(230,57,70,0.5)' : 'none'}}>{w.w}</span>;
        })}
      </div>
    </div>
  ) : null;

  return (
    <AbsoluteFill style={{background: ALA, overflow: 'hidden'}}>
      <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, transform: `scale(${S})`, transformOrigin: '0 0', fontFamily: FONT, overflow: 'hidden', background: ALA}}>
        {scenes.map((fn, i) => visible(i) ? <div key={i} style={{position: 'absolute', inset: 0, overflow: 'hidden', ...wrapT(i)}}><Bg t={t} dark={dark(i)} split={i === 6} />{fn()}</div> : null)}
        {capLayer}
      </div>
    </AbsoluteFill>
  );
};
