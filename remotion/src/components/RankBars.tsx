// Integrity Hospital reel: ONE 3D scene of glowing glass bars ranked (countdown 3 -> 1), camera glides bar to bar, labels and counters follow the bars.
// Style source: the "glass bars ranking" reel type of the creator style card (result-first hook number, countdown, counters, comment/follow CTA).
// Real three.js objects: bars grow with their own motion, glow pulse, mirrored reflection, rising particles, camera glide.
// All numbers come from rankbars/rankbars.json, the SAME file scripts/rankbars_check.py (./run motion-check) reads. Deterministic per frame.
import React from 'react';
import {AbsoluteFill, Img, interpolate, random, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {FONTS} from '../ext/fonts';
import R from './rankbars/rankbars.json';

export type RankProps = {ev: Record<string, number>; end_s: number; logo?: {src: string; t0: number}};
type V3 = [number, number, number];
type Bar = {id: string; name: string; pct: number; x: number; h: number; ev: string; grow: number; color: string; tag: string; rank: number};
const BARS = R.bars as Bar[];
const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
const ease = (x: number) => 1 - Math.pow(1 - clamp01(x), 3);
const smooth = (x: number) => {const k = clamp01(x); return k * k * (3 - 2 * k);};
const back = (x: number) => {const k = clamp01(x); return 1 + 2.2 * Math.pow(k - 1, 3) + 1.2 * Math.pow(k - 1, 2);};

export const camAt = (t: number, ev: Record<string, number>): {pos: V3; look: V3} => {
  const keys = R.camera.keys
    .map((k) => ({t: (ev[k.ev] ?? 0) + k.dt, pos: k.pos as V3, look: k.look as V3}))
    .sort((a, b) => a.t - b.t);
  let i = 0;
  while (i < keys.length - 1 && t >= keys[i + 1].t) i++;
  const a = keys[i], b = keys[Math.min(i + 1, keys.length - 1)];
  const k = a === b ? 0 : smooth((t - a.t) / Math.max(0.001, b.t - a.t));
  const pos = a.pos.map((p, j) => p + (b.pos[j] - p) * k) as V3;
  pos[0] += Math.sin(t * 0.5) * 0.12;
  pos[1] += Math.sin(t * 0.37) * 0.06;
  return {pos, look: a.look.map((p, j) => p + (b.look[j] - p) * k) as V3};
};

const barH = (b: Bar, t: number, ev: Record<string, number>) => {
  const t0 = ev[b.ev] ?? 1e9;
  if (t < t0) return 0;
  return b.h * Math.min(1.04, back((t - t0) / b.grow)) * (b.id === 'n1' ? 1 : 1);
};

const Rig: React.FC<{pos: V3; look: V3}> = ({pos, look}) => {
  const {camera} = useThree();
  camera.position.set(pos[0], pos[1], pos[2]);
  camera.lookAt(look[0], look[1], look[2]);
  camera.updateProjectionMatrix();
  return null;
};

const GlassBar: React.FC<{b: Bar; h: number; t: number; mirror?: boolean}> = ({b, h, t, mirror}) => {
  const w = R.bar_w;
  if (h < 0.01) return null;
  const hh = h;
  const pulse = 0.5 + 0.5 * Math.sin(t * 3 + b.x);
  const op = mirror ? 0.16 : 1;
  const post = 0.045;
  return (
    <group position={[b.x, 0, 0]} scale={[1, mirror ? -1 : 1, 1]}>
      <mesh position={[0, hh / 2, 0]}>
        <boxGeometry args={[w, hh, w]} />
        <meshStandardMaterial color={b.color} transparent opacity={0.5 * op} emissive={b.color} emissiveIntensity={0.7 + 0.4 * pulse} roughness={0.12} metalness={0.35} depthWrite={false} />
      </mesh>
      <mesh position={[0, hh / 2, 0]}>
        <boxGeometry args={[w * 0.4, hh, w * 0.4]} />
        <meshBasicMaterial color="#E9FFFA" transparent opacity={(0.16 + 0.1 * pulse) * op} depthWrite={false} />
      </mesh>
      {[[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([sx, sz], i) => (
        <mesh key={i} position={[(sx * w) / 2, hh / 2, (sz * w) / 2]}>
          <boxGeometry args={[post, hh, post]} />
          <meshBasicMaterial color={b.color} transparent opacity={0.95 * op} />
        </mesh>
      ))}
      <mesh position={[0, hh, 0]}>
        <boxGeometry args={[w + 0.04, 0.05, w + 0.04]} />
        <meshBasicMaterial color="#FFFFFF" transparent opacity={0.95 * op} />
      </mesh>
    </group>
  );
};

const Ring: React.FC<{x: number; t: number; t0: number; color: string}> = ({x, t, t0, color}) => {
  const a = (t - t0) / 1.0;
  if (a < 0 || a > 1) return null;
  const s = 1 + a * 3.2;
  return (
    <mesh position={[x, 0.02, 0]} rotation={[-Math.PI / 2, 0, 0]} scale={[s, s, s]}>
      <ringGeometry args={[0.95, 1.0, 64]} />
      <meshBasicMaterial color={color} transparent opacity={(1 - a) * 0.8} depthWrite={false} />
    </mesh>
  );
};

const Scene3D: React.FC<{t: number; ev: Record<string, number>; cam: {pos: V3; look: V3}}> = ({t, ev, cam}) => {
  const ghostOp = clamp01((t - (ev.ghosts ?? 0)) / 0.6);
  const w = R.bar_w;
  return (
    <>
      <Rig pos={cam.pos} look={cam.look} />
      <fog attach="fog" args={['#05141B', 20, 46]} />
      <ambientLight intensity={0.55} />
      <pointLight position={[0, 7, 6]} intensity={80} color="#BFFFF0" distance={30} />
      {BARS.map((b) => <pointLight key={b.id} position={[b.x, 1.2 + barH(b, t, ev) * 0.5, 3]} intensity={barH(b, t, ev) > 0 ? 3 : 0} color={b.color} distance={7} />)}
      {/* floor: dark glass plate over the mirrored bars + grid */}
      {BARS.map((b) => <GlassBar key={`m${b.id}`} b={b} h={barH(b, t, ev)} t={t} mirror />)}
      <mesh position={[0, -0.005, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[60, 60]} />
        <meshStandardMaterial color="#06161D" transparent opacity={0.86} roughness={0.35} metalness={0.4} />
      </mesh>
      <gridHelper args={[60, 60, '#2FB5B0', '#17636B']} position={[0, 0.003, 0]} />
      {/* ghost plinths: where the three bars will stand */}
      {BARS.map((b) => (
        <group key={`g${b.id}`} position={[b.x, 0.01, 0]}>
          {[[0, w / 2, w + 0.1, 0.04], [0, -w / 2, w + 0.1, 0.04], [w / 2, 0, 0.04, w + 0.1], [-w / 2, 0, 0.04, w + 0.1]].map(([px, pz, sx, sz], i) => (
            <mesh key={i} position={[px, 0, pz]} rotation={[-Math.PI / 2, 0, 0]}>
              <planeGeometry args={[sx, sz]} />
              <meshBasicMaterial color={b.color} transparent opacity={ghostOp * (0.55 + 0.25 * Math.sin(t * 3 + i))} />
            </mesh>
          ))}
        </group>
      ))}
      {BARS.map((b) => <GlassBar key={b.id} b={b} h={barH(b, t, ev)} t={t} />)}
      {BARS.map((b) => <Ring key={`r${b.id}`} x={b.x} t={t} t0={ev[b.ev] ?? 1e9} color={b.color} />)}
      {Array.from({length: 70}).map((_, i) => {
        const life = 7 + random(`pl${i}`) * 5;
        const k = ((t + random(`pp${i}`) * life) % life) / life;
        return (
          <mesh key={i} position={[(random(`px${i}`) - 0.5) * 14 + Math.sin(t * 0.4 + i) * 0.3, k * 9, -2 + random(`pz${i}`) * 5]} scale={[0.04, 0.04, 0.04]}>
            <sphereGeometry args={[1, 6, 6]} />
            <meshBasicMaterial color="#9FFFEA" transparent opacity={Math.sin(Math.PI * k) * 0.55} />
          </mesh>
        );
      })}
    </>
  );
};

// project a world point with the same camera the 3D canvas uses -> 1080x1920 design pixels
const makeProj = (cam: {pos: V3; look: V3}, w: number, h: number) => {
  const c = new THREE.PerspectiveCamera(R.fov, w / h, 0.1, 80);
  c.position.set(...cam.pos);
  c.lookAt(...cam.look);
  c.updateMatrixWorld();
  c.updateProjectionMatrix();
  return (p: V3) => {
    const v = new THREE.Vector3(...p).project(c);
    return {x: (v.x * 0.5 + 0.5) * 1080, y: (-v.y * 0.5 + 0.5) * 1920};
  };
};

const FONT = () => FONTS['Inter'];
const HEAD = () => FONTS['Montserrat'] ?? FONTS['Inter'];

const Label: React.FC<{b: Bar; t: number; ev: Record<string, number>; proj: (p: V3) => {x: number; y: number}; sc: number; end: number}> = ({b, t, ev, proj, sc, end}) => {
  const t0 = ev[b.ev] ?? 1e9;
  if (t < t0 || t > end) return null;
  const a = t - t0;
  const h = barH(b, t, ev);
  const top = proj([b.x, h, 0]);
  const x = Math.min(800, Math.max(280, top.x));
  const y = Math.min(960, Math.max(300, top.y - 300));
  const pop = a < 0.4 ? back(a / 0.4) : 1;
  const val = Math.round(b.pct * ease(a / Math.max(0.6, b.grow)));
  const fade = clamp01((end - t) / 0.3);
  return (
    <div style={{position: 'absolute', left: (x - 230) * sc, top: y * sc, width: 460 * sc, textAlign: 'center', transform: `scale(${pop})`, opacity: fade, fontFamily: FONT()}}>
      <div style={{display: 'inline-flex', alignItems: 'center', gap: 14 * sc, background: 'rgba(5,20,27,0.78)', border: `${3 * sc}px solid ${b.color}`, borderRadius: 40 * sc, padding: `${6 * sc}px ${22 * sc}px`, boxShadow: `0 0 ${24 * sc}px ${b.color}88`}}>
        <span style={{fontWeight: 900, fontSize: 44 * sc, color: b.color, fontFamily: HEAD()}}>{`#${b.rank}`}</span>
        <span style={{fontWeight: 800, fontSize: 40 * sc, color: '#FFFFFF', letterSpacing: 1 * sc, fontFamily: HEAD()}}>{b.name}</span>
      </div>
      <div style={{fontWeight: 900, fontSize: 150 * sc, lineHeight: 1.0, color: '#FFFFFF', fontFamily: HEAD(), textShadow: `0 0 ${34 * sc}px ${b.color}, 0 ${6 * sc}px ${14 * sc}px rgba(0,0,0,0.6)`}}>
        {`${val}%`}
      </div>
    </div>
  );
};

const Big: React.FC<{t: number; t0: number; t1: number; target: number; suffix: string; line1: string; line2: string; sc: number; top: number; color?: string; fmt?: (n: number) => string}> = ({t, t0, t1, target, suffix, line1, line2, sc, top, color = '#19E3B5', fmt}) => {
  if (t < t0 || t > t1) return null;
  const a = t - t0;
  const k = ease(a / 1.0);
  const val = Math.round(target * k);
  const op = clamp01(a / 0.25) * clamp01((t1 - t) / 0.35);
  const pop = a < 0.4 ? back(a / 0.4) : 1;
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: top * sc, textAlign: 'center', opacity: op, transform: `scale(${pop})`, fontFamily: FONT()}}>
      <div style={{fontWeight: 900, fontSize: 300 * sc, lineHeight: 0.95, color: '#FFFFFF', fontFamily: HEAD(), textShadow: `0 0 ${60 * sc}px ${color}, 0 ${8 * sc}px ${18 * sc}px rgba(0,0,0,0.6)`}}>{`${fmt ? fmt(val) : val}${suffix}`}</div>
      <div style={{fontWeight: 800, fontSize: 52 * sc, color, letterSpacing: 2 * sc, marginTop: 12 * sc, fontFamily: HEAD()}}>{line1}</div>
      <div style={{fontWeight: 800, fontSize: 58 * sc, color: '#FFFFFF', letterSpacing: 1 * sc, marginTop: 6 * sc, fontFamily: HEAD()}}>{line2}</div>
    </div>
  );
};

const HookQ: React.FC<{t: number; t1: number; sc: number}> = ({t, t1, sc}) => {
  if (t > t1) return null;
  const k = back(t / 0.45);
  const op = clamp01((t1 - t) / 0.2);
  return (
    <div style={{position: 'absolute', left: 50 * sc, right: 50 * sc, top: 400 * sc, textAlign: 'center', opacity: op, transform: `scale(${Math.max(0.2, k)})`, fontFamily: HEAD(), fontWeight: 900, fontSize: 150 * sc, lineHeight: 1.0, color: '#FFFFFF', textShadow: `0 0 ${50 * sc}px #19E3B5, 0 ${8 * sc}px ${18 * sc}px rgba(0,0,0,0.6)`}}>
      <div>IS AI READING</div>
      <div style={{color: '#19E3B5'}}>YOUR SCAN?</div>
    </div>
  );
};

const CHIPS: Record<string, string> = {n3: 'ALERTS THE STROKE TEAM FASTER', n2: 'SPOTS IRREGULAR RHYTHM (AFIB)', n1: 'LUNG NODULES, FRACTURES, BLEEDS'};
const Chip: React.FC<{b: Bar; t: number; ev: Record<string, number>; sc: number; end: number}> = ({b, t, ev, sc, end}) => {
  const t0 = (ev[b.ev] ?? 1e9) + 3.0;
  if (t < t0 || t > end) return null;
  const a = t - t0;
  const pop = a < 0.4 ? back(a / 0.4) : 1;
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: 1138 * sc, display: 'flex', justifyContent: 'center', transform: `scale(${pop})`, opacity: clamp01((end - t) / 0.25)}}>
      <div style={{background: b.color, color: '#04141A', fontFamily: HEAD(), fontWeight: 900, fontSize: 34 * sc, letterSpacing: 1.5 * sc, borderRadius: 40 * sc, padding: `${10 * sc}px ${28 * sc}px`, boxShadow: `0 0 ${28 * sc}px ${b.color}`}}>{CHIPS[b.id]}</div>
    </div>
  );
};

const GhostTag: React.FC<{b: Bar; t: number; ev: Record<string, number>; proj: (p: V3) => {x: number; y: number}; sc: number}> = ({b, t, ev, proj, sc}) => {
  const t0 = ev.ghosts ?? 1e9, t1 = (ev.n3 ?? 1e9) - 0.15;   // tags leave when the camera dives onto the first bar
  if (t < t0 || t > t1 + 0.05) return null;
  const a = t - t0;
  const pop = a < 0.5 ? back((a - 0.1 * (3 - b.rank)) / 0.4) : 1;
  const p = proj([b.x, 0.1, 0]);
  const x = Math.min(860, Math.max(220, p.x));
  return (
    <div style={{position: 'absolute', left: (x - 150) * sc, top: (p.y - 250) * sc, width: 300 * sc, textAlign: 'center', transform: `scale(${Math.max(0, pop)})`, fontFamily: HEAD(), opacity: clamp01((t1 - t) / 0.2)}}>
      <div style={{fontWeight: 900, fontSize: 130 * sc, lineHeight: 1, color: b.color, textShadow: `0 0 ${30 * sc}px ${b.color}`}}>{`#${b.rank}`}</div>
      <div style={{fontWeight: 800, fontSize: 30 * sc, letterSpacing: 1 * sc, color: '#FFFFFF'}}>{b.name}</div>
    </div>
  );
};

const FollowCard: React.FC<{t: number; t0: number; t1: number; sc: number}> = ({t, t0, t1, sc}) => {
  if (t < t0 || t > t1) return null;
  const a = t - t0, pop = a < 0.45 ? back(a / 0.45) : 1, glow = 0.5 + 0.5 * Math.sin(a * 6);
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: 360 * sc, display: 'flex', justifyContent: 'center', transform: `scale(${pop})`}}>
      <div style={{background: '#FFFFFF', borderRadius: 60 * sc, padding: `${28 * sc}px ${52 * sc}px`, textAlign: 'center', boxShadow: `0 0 ${(30 + 30 * glow) * sc}px rgba(25,227,181,0.8), 0 ${10 * sc}px ${28 * sc}px rgba(0,0,0,0.5)`, fontFamily: FONT()}}>
        <div style={{fontWeight: 900, fontSize: 68 * sc, color: '#0A6E5C', letterSpacing: -1 * sc, fontFamily: HEAD()}}>FOLLOW INTEGRITY HOSPITAL</div>
        <div style={{fontWeight: 700, fontSize: 40 * sc, color: '#10222B', marginTop: 6 * sc}}>for more health + AI explained</div>
      </div>
    </div>
  );
};

const LogoEnd: React.FC<{t: number; logo: {src: string; t0: number}; fps: number}> = ({t, logo, fps}) => {
  const bg = interpolate(t, [logo.t0, logo.t0 + 0.35], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const sp = spring({frame: Math.round((t - logo.t0 - 0.2) * fps), fps, config: {damping: 14, stiffness: 120}});
  const op = interpolate(t, [logo.t0 + 0.2, logo.t0 + 0.6], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{background: '#FFFFFF', opacity: bg}}>
      <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
        <Img src={staticFile(logo.src)} style={{width: 1400, height: 1400, opacity: op, transform: `scale(${0.82 + 0.18 * Math.min(1.08, sp)})`}} />
      </div>
    </AbsoluteFill>
  );
};

export const RankBars: React.FC<RankProps> = ({ev, logo}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;
  const sc = width / 1080;
  const cam = camAt(t, ev);
  const proj = makeProj(cam, 1080, 1920);
  const E = (n: string) => ev[n] ?? 1e9;
  const hookOp = clamp01((E('ghosts') - t) / 0.4);
  const dots = 'radial-gradient(rgba(120,220,210,0.10) 2px, transparent 2.5px)';
  return (
    <AbsoluteFill style={{background: 'radial-gradient(120% 80% at 50% 25%, #0D3A44 0%, #06202A 45%, #040E14 100%)'}}>
      <AbsoluteFill style={{backgroundImage: dots, backgroundSize: `${54 * sc}px ${54 * sc}px`}} />
      <ThreeCanvas width={width} height={height} camera={{fov: R.fov, position: cam.pos, near: 0.1, far: 80}} style={{position: 'absolute', inset: 0}}>
        <Scene3D t={t} ev={ev} cam={cam} />
      </ThreeCanvas>
      {/* top frame: watermark + headline pill */}
      <div style={{position: 'absolute', left: 0, right: 0, top: 150 * sc, textAlign: 'center', fontFamily: HEAD(), fontWeight: 800, fontSize: 34 * sc, letterSpacing: 5 * sc, color: 'rgba(235,255,250,0.85)'}}>INTEGRITY HOSPITAL</div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 210 * sc, textAlign: 'center', fontFamily: FONT()}}>
        <span style={{display: 'inline-block', background: '#19E3B5', color: '#042A24', fontWeight: 900, fontSize: 36 * sc, letterSpacing: 2 * sc, borderRadius: 40 * sc, padding: `${8 * sc}px ${28 * sc}px`, fontFamily: HEAD()}}>MEDICAL AI, RANKED</span>
      </div>
      <HookQ t={t} t1={E('hook2') + 0.1} sc={sc} />
      <Big t={t} t0={E('hook2')} t1={E('ghosts') + 0.2} target={76} suffix="%" line1="OF ALL FDA-CLEARED MEDICAL AI" line2="DOES JUST ONE JOB" sc={sc} top={360} />
      {BARS.map((b) => <Chip key={`c${b.id}`} b={b} t={t} ev={ev} sc={sc} end={b.id === 'n1' ? E('wrap') + 0.1 : E(BARS[BARS.indexOf(b) + 1].ev) - 0.1} />)}
      {BARS.map((b) => <GhostTag key={`gt${b.id}`} b={b} t={t} ev={ev} proj={proj} sc={sc} />)}
      {BARS.map((b, i) => <Label key={b.id} b={b} t={t} ev={ev} proj={proj} sc={sc} end={i < BARS.length - 1 ? E(BARS[i + 1].ev) - 0.1 : E('wrap') + 0.2} />)}
      <Big t={t} t0={E('wrap')} t1={E('follow') - 0.1} target={1000} suffix="+" line1="AI TOOLS ALREADY FDA-CLEARED" line2="THEY ASSIST DOCTORS" sc={sc} top={330} color="#FFD36B" fmt={(n) => (n >= 1000 ? '1,000' : String(n))} />
      <FollowCard t={t} t0={E('follow')} t1={logo ? logo.t0 : 1e9} sc={sc} />
      <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 560 * sc, background: 'linear-gradient(180deg, rgba(4,14,20,0) 0%, rgba(4,14,20,0.6) 100%)'}} />
      <div style={{position: 'absolute', left: 0, right: 0, top: 1810 * sc, textAlign: 'center', fontFamily: FONT(), fontWeight: 600, fontSize: 26 * sc, letterSpacing: 1 * sc, color: 'rgba(220,245,240,0.6)'}}>Source: FDA AI-enabled medical devices list (share of authorised devices)</div>
      {logo && t >= logo.t0 ? <LogoEnd t={t} logo={logo} fps={fps} /> : null}
    </AbsoluteFill>
  );
};
