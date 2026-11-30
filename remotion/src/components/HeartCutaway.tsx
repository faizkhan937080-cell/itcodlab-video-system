// Integrity Hospital reel: ONE continuous 3D cutaway of the human heart that is built on screen, problem -> fix, in the mildly.elsewhere
// way (cut-open object on a layered-earth block, tiny stylised engineers for scale, slow camera). Real three.js objects, every part moves
// by itself (pump pulse, valve flaps, blood cells, sparks, lung water). Deterministic per frame (function of scene time t).
// All geometry numbers come from cutaway/heart.json, the SAME file scripts/cutaway_check.py (./run motion-check) reads.
import React, {useMemo} from 'react';
import {AbsoluteFill, Img, interpolate, random, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {FONTS} from '../ext/fonts';
import H from './cutaway/heart.json';

export type HeartCap = {t0: number; t1: number; text: string};
export type HeartProps = {ev: Record<string, number>; caps: HeartCap[]; end_s: number; logo?: {src: string; t0: number}; cap_bottom?: number};

const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
const ease = (x: number) => 1 - Math.pow(1 - clamp01(x), 3);
const smooth = (x: number) => {const k = clamp01(x); return k * k * (3 - 2 * k);};
const back = (x: number) => {const k = clamp01(x); return 1 + 2.2 * Math.pow(k - 1, 3) + 1.2 * Math.pow(k - 1, 2);};
const grow = (t: number, t0: number, d = 0.7) => (t < t0 ? 0 : back((t - t0) / d));
type V3 = [number, number, number];
type ChKey = 'single' | 'rv' | 'lv' | 'ra' | 'la';
const CH = H.chambers as Record<ChKey, {c: V3; r: V3; tilt: number; wall: number; pivot: string}>;
const M = H.motion;
const V = H.valves as unknown as Record<string, {c: V3; r: number; dir: number; av: boolean}>;

export const chExt = (k: ChKey) => {
  const {r, tilt} = CH[k];
  return {x: Math.hypot(r[0] * Math.cos(tilt), r[1] * Math.sin(tilt)), y: Math.hypot(r[0] * Math.sin(tilt), r[1] * Math.cos(tilt))};
};
const bottomOf = (k: ChKey) => CH[k].c[1] - chExt(k).y;
const pivotY = (k: ChKey) => (CH[k].pivot === 'centre' ? CH[k].c[1] : bottomOf(k));
const wallZ = (k: ChKey, x: number, y: number) => {
  const {c, r, wall} = CH[k];
  const q = 1 - Math.pow((x - c[0]) / (r[0] - wall), 2) - Math.pow((y - c[1]) / (r[1] - wall), 2);
  return c[2] - (r[2] - wall) * Math.sqrt(Math.max(0, q));
};

// heartbeat curve: sharp squeeze, slower relax. c = cycle fraction 0..1
const squeeze = (c: number) => (c < 0.14 ? Math.sin((c / 0.14) * Math.PI / 2) : Math.exp(-(c - 0.14) * 5.5));
const cyc = (t: number, ph: number) => (((t / M.beat_s + ph) % 1) + 1) % 1;

const shellGeo = new THREE.SphereGeometry(1, 40, 28, Math.PI, Math.PI);   // back half only: open towards the camera (cut away)
const ringCache = new Map<string, THREE.ShapeGeometry>();
const cutRing = (rx: number, ry: number, w: number) => {
  const key = `${rx}-${ry}-${w}`;
  if (!ringCache.has(key)) {
    const s = new THREE.Shape();
    s.absellipse(0, 0, rx, ry, 0, Math.PI * 2, false, 0);
    const hole = new THREE.Path();
    hole.absellipse(0, 0, rx - w, ry - w, 0, Math.PI * 2, true, 0);
    s.holes.push(hole);
    ringCache.set(key, new THREE.ShapeGeometry(s, 48));
  }
  return ringCache.get(key)!;
};
const tubeCache = new Map<string, THREE.TubeGeometry>();
const tube = (key: string, pts: number[][], r: number, seg = 40) => {
  if (!tubeCache.has(key)) tubeCache.set(key, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(p[0], p[1], p[2]))), seg, r, 12, false));
  return tubeCache.get(key)!;
};
const partialTube = (key: string, pts: number[][], r: number, frac: number, steps = 30) => {
  const curve = new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(p[0], p[1], p[2])));
  const k = Math.max(0, Math.min(steps, Math.round(frac * steps)));
  if (k < 2) return null;
  const id = `${key}-${k}`;
  if (!tubeCache.has(id)) {
    const sub = Array.from({length: k + 1}, (_, i) => curve.getPoint(i / steps));
    tubeCache.set(id, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(sub), k * 3, r, 8, false));
  }
  return tubeCache.get(id)!;
};
const curveOf = (pts: number[][]) => new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(p[0], p[1], p[2])));

// ---------------------------------------------------------------- parts
const geoCache = new Map<string, {outer: THREE.BufferGeometry; inner: THREE.BufferGeometry; ring: THREE.BufferGeometry}>();
// Geometry is baked in the chamber's pivot frame: ellipsoid scaled, tilted, moved, and the two ventricles flattened against the septum plane
// (x clamped) so they share one flat wall like a real heart.
const chamberGeo = (k: ChKey) => {
  if (geoCache.has(k)) return geoCache.get(k)!;
  const {c, r, tilt, wall} = CH[k];
  const piv = pivotY(k);
  const xp = k === 'rv' ? H.motion.septum.x - H.motion.septum.w / 2 - c[0] : k === 'lv' ? H.motion.septum.x + H.motion.septum.w / 2 - c[0] : null;
  const bake = (g: THREE.BufferGeometry, sx: number, sy: number, sz: number, z0 = 0) => {
    const p = g.attributes.position as THREE.BufferAttribute;
    const ct = Math.cos(tilt), st = Math.sin(tilt);
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i) * sx, y = p.getY(i) * sy, z = p.getZ(i) * sz + z0;
      let X = x * ct - y * st, Y = x * st + y * ct + (c[1] - piv);
      if (xp !== null) X = k === 'rv' ? Math.min(X, xp) : Math.max(X, xp);
      p.setXYZ(i, X, Y, z);
    }
    g.computeVertexNormals();
    return g;
  };
  const outer = bake(shellGeo.clone(), r[0], r[1], r[2]);
  const inner = bake(shellGeo.clone(), r[0] - wall, r[1] - wall, r[2] - wall);
  const ring = bake(cutRing(r[0], r[1], wall).clone(), 1, 1, 1, 0.004);
  const out = {outer, inner, ring};
  geoCache.set(k, out);
  return out;
};

const Chamber: React.FC<{k: ChKey; vis: number; pulse: number; cut: string; inner?: string; outer?: string}> = ({k, vis, pulse, cut, inner = '#D85F4B', outer = '#9A2A24'}) => {
  if (vis <= 0.001) return null;
  const {c} = CH[k];
  const amp = (M.pulse_amp as Record<string, number>)[k] ?? 0.05;
  const piv = pivotY(k);    // ventricles squeeze about their lowest point: they never sink into the pedestal
  const s = vis * (1 + amp * pulse);
  const g = chamberGeo(k);
  return (
    <group position={[c[0], piv, c[2]]} scale={[s, s, s]}>
      <mesh geometry={g.outer}><meshStandardMaterial color={outer} roughness={0.5} /></mesh>
      <mesh geometry={g.inner}><meshStandardMaterial color={inner} roughness={0.55} side={THREE.BackSide} emissive={inner} emissiveIntensity={0.12} /></mesh>
      <mesh geometry={g.ring}><meshStandardMaterial color={cut} roughness={0.7} side={THREE.DoubleSide} /></mesh>
    </group>
  );
};

const Bar: React.FC<{a: V3; b: V3; r: number; color: string; emissive?: string}> = ({a, b, r, color, emissive}) => {
  const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b);
  const d = B.clone().sub(A), len = Math.max(0.0001, d.length());
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize());
  const m = A.clone().add(B).multiplyScalar(0.5);
  return (
    <mesh position={[m.x, m.y, m.z]} quaternion={q} scale={[1, len, 1]}>
      <cylinderGeometry args={[r, r, 1, 8]} />
      <meshStandardMaterial color={color} roughness={0.5} emissive={emissive ?? '#000000'} emissiveIntensity={emissive ? 1.2 : 0} />
    </mesh>
  );
};

// flap tip position for valve v, flap f (0 left, 1 right) at opening angle a (same maths as the mesh in Valve)
const flapTip = (v: string, f: number, a: number): V3 => {
  const {c, r, dir} = V[v];
  const len = r * M.flap_len_frac;
  const hx = c[0] + (f === 0 ? -r : r);
  return [hx + (f === 0 ? 1 : -1) * len * Math.cos(dir * a), c[1] + len * Math.sin(dir * a), c[2]];
};

const Valve: React.FC<{v: string; vis: number; a: number}> = ({v, vis, a}) => {
  if (vis <= 0.001) return null;
  const {c, r, dir} = V[v];
  const len = r * M.flap_len_frac;
  return (
    <group position={[c[0], c[1], c[2]]} scale={[vis, vis, vis]}>
      <mesh rotation={[Math.PI / 2, 0, 0]}><torusGeometry args={[r + 0.03, 0.045, 10, 36]} /><meshStandardMaterial color="#F3E3C6" roughness={0.4} /></mesh>
      {[0, 1].map((f) => {
        const sgn = f === 0 ? 1 : -1;
        return (
          <group key={f} position={[-sgn * r, 0, 0]} rotation={[0, 0, sgn * dir * a]}>
            <mesh position={[sgn * len / 2, 0, 0]}><boxGeometry args={[len, 0.04, 0.34]} /><meshStandardMaterial color="#F5D98C" roughness={0.35} emissive="#7a5a10" emissiveIntensity={0.25} /></mesh>
          </group>
        );
      })}
    </group>
  );
};

const Lung: React.FC<{id: 'lung_l' | 'lung_r'; water: number; swell: number; t: number}> = ({id, water, swell, t}) => {
  const L = H.lungs.find((l) => l.id === id)!;
  const bump = useMemo(() => {
    const g = new THREE.SphereGeometry(1, 36, 28);
    const p = g.attributes.position as THREE.BufferAttribute;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
      const n = 1 + 0.07 * Math.sin(x * 7 + y * 5) * Math.cos(z * 6 + y * 4) + 0.04 * Math.sin(y * 13 + x * 3);
      p.setXYZ(i, x * n, y * n, z * n);
    }
    g.computeVertexNormals();
    return g;
  }, []);
  const s = 1 + swell;
  return (
    <group position={L.c as V3} scale={[s, s, s]}>
      <mesh geometry={bump} scale={L.r as V3}><meshStandardMaterial color="#EBA5AC" roughness={0.6} transparent opacity={0.72} /></mesh>
      {water > 0.01 ? <mesh position={[0, -L.r[1] * 0.86 * (1 - water), 0]} scale={[L.r[0] * 0.86 * Math.min(1, 0.4 + water), L.r[1] * 0.86 * water, L.r[2] * 0.8]}><sphereGeometry args={[1, 28, 20]} /><meshStandardMaterial color="#3D86E0" roughness={0.15} transparent opacity={0.85} emissive="#12306a" emissiveIntensity={0.4} /></mesh> : null}
      {water > 0.4 ? Array.from({length: 7}).map((_, i) => {
        const u = ((t * 0.9 + random(`${id}-d${i}`)) % 1);
        return <mesh key={i} position={[(random(`${id}-x${i}`) - 0.5) * L.r[0] * 1.2, -L.r[1] * 0.9 - u * 1.3, (random(`${id}-z${i}`) - 0.5) * 0.4]} scale={[0.05, 0.08, 0.05]}><sphereGeometry args={[1, 8, 8]} /><meshStandardMaterial color="#6DB2FF" emissive="#2a5aa8" emissiveIntensity={0.6} transparent opacity={1 - u * 0.8} /></mesh>;
      }) : null}
    </group>
  );
};

const Person: React.FC<{p: typeof H.people[number]; t: number; wave?: number}> = ({p, t, wave = 0}) => {
  const ph = t * p.speed + p.phase;
  const tri = Math.abs(((ph % 2) + 2) % 2 - 1);                 // 0..1..0
  const x = p.x0 + (p.x1 - p.x0) * smooth(tri);
  const dirx = ((((ph % 2) + 2) % 2) < 1 ? 1 : -1) * Math.sign(p.x1 - p.x0);
  const step = t * 7 + p.phase * 9;
  const sw = Math.sin(step) * 0.55;
  const bob = Math.abs(Math.sin(step)) * 0.025;
  const hh = p.h;
  return (
    <group position={[x, bob, p.z]} rotation={[0, dirx > 0 ? 0 : Math.PI, 0]}>
      <mesh position={[0, 0.001, 0]} rotation={[-Math.PI / 2, 0, 0]} scale={[1, 1, 1]}><circleGeometry args={[0.16, 16]} /><meshBasicMaterial color="#2a1a0c" transparent opacity={0.28} /></mesh>
      {[-1, 1].map((s) => (
        <group key={s} position={[0, hh * 0.4, s * 0.045]} rotation={[0, 0, sw * s]}>
          <mesh position={[0, -hh * 0.2, 0]}><cylinderGeometry args={[0.032, 0.03, hh * 0.4, 8]} /><meshStandardMaterial color="#2F3E66" roughness={0.7} /></mesh>
        </group>
      ))}
      <mesh position={[0, hh * 0.55, 0]}><capsuleGeometry args={[0.085, hh * 0.2, 4, 10]} /><meshStandardMaterial color={(p as any).color ?? '#F28C28'} roughness={0.6} /></mesh>
      {[-1, 1].map((s) => (
        <group key={`a${s}`} position={[0, hh * 0.66, s * 0.12]} rotation={[0, 0, s === 1 && wave > 0 ? 2.5 + 0.35 * Math.sin(t * 10) : -sw * s]}>
          <mesh position={[0, -0.09, 0]}><cylinderGeometry args={[0.024, 0.022, 0.2, 8]} /><meshStandardMaterial color={(p as any).color ?? '#F28C28'} roughness={0.7} /></mesh>
        </group>
      ))}
      <mesh position={[0, hh * 0.84, 0]}><sphereGeometry args={[0.075, 14, 12]} /><meshStandardMaterial color="#E9B48D" roughness={0.7} /></mesh>
      <mesh position={[0, hh * 0.875, 0]}><sphereGeometry args={[0.086, 14, 10, 0, Math.PI * 2, 0, Math.PI / 2]} /><meshStandardMaterial color="#FFD21F" roughness={0.4} /></mesh>
    </group>
  );
};

// ---------------------------------------------------------------- scene
const CAM = H.camera;
const camAt = (t: number, ev: Record<string, number>) => {
  const keys = CAM.keys.map((k) => ({t: (ev[k.ev] ?? 0) + k.dt, pos: k.pos, look: k.look})).sort((a, b) => a.t - b.t);
  let i = 0;
  while (i < keys.length - 1 && t >= keys[i + 1].t) i++;
  const a = keys[i], b = keys[Math.min(i + 1, keys.length - 1)];
  const k = a === b ? 0 : smooth((t - a.t) / Math.max(0.001, b.t - a.t));
  const lerp = (p: number[], q: number[]) => p.map((v, j) => v + (q[j] - v) * k) as V3;
  const sway = Math.sin(t * 0.5) * 0.25;
  const pos = lerp(a.pos, b.pos);
  return {pos: [pos[0] + sway, pos[1], pos[2]] as V3, look: lerp(a.look, b.look)};
};

const Rig: React.FC<{pos: V3; look: V3}> = ({pos, look}) => {
  const {camera} = useThree();
  camera.position.set(pos[0], pos[1], pos[2]);
  camera.lookAt(look[0], look[1], look[2]);
  camera.updateProjectionMatrix();
  return null;
};

const rimPts = (k: 'lv' | 'rv', a0: number, a1: number, n: number): number[][] => {
  const {c, r, tilt, wall} = CH[k];
  const rx = r[0] - wall / 2, ry = r[1] - wall / 2;
  return Array.from({length: n}, (_, i) => {
    const a = ((a0 + (a1 - a0) * (i / (n - 1))) * Math.PI) / 180;
    const x = rx * Math.cos(a), y = ry * Math.sin(a);
    return [c[0] + x * Math.cos(tilt) - y * Math.sin(tilt), c[1] + x * Math.sin(tilt) + y * Math.cos(tilt), 0.05];
  });
};
export const VINES: Record<string, number[][]> = {
  lv_a: [[0.45, 2.84, 0.05], ...rimPts('lv', 100, -70, 9)],
  lv_b: [[0.45, 2.84, 0.05], ...rimPts('lv', 104, 250, 9)].map((p, i) => (i === 1 ? [0.62, 2.95, 0.05] : p)),
  rv_a: [[0.45, 2.84, 0.06], [0.1, 3.05, 0.12], [-0.4, 3.0, 0.1], ...rimPts('rv', 70, 250, 9)],
};

const flowU = (i: number, n: number, t: number, speed: number, u0: number, mode: 'fwd' | 'slosh') => {
  const base = ((t * speed + i / n) % 1 + 1) % 1;
  if (mode === 'slosh') return u0 + (0.5 - 0.5 * Math.cos(t * 3.2 + i * 0.9)) * 0.5;
  return u0 + base * (1 - u0);
};

// ---------------------------------------------------------------- crane loads, dust, callouts, counters
const dropOff = (t: number, t0: number, dur: number, h: number) => {
  if (t < t0) return h;
  const k = clamp01((t - t0) / dur);
  const land = t - (t0 + dur);
  const lift = land > 0 ? 0.06 * Math.exp(-7 * land) * Math.abs(Math.sin(land * 16)) : 0;   // rebounds upward only, never into the base
  return h * Math.pow(1 - k, 2) + lift;
};

const Dust: React.FC<{foot: V3; t: number; t0: number; w: number}> = ({foot, t, t0, w}) => {
  const a = t - t0;
  if (a < 0 || a > 0.9) return null;
  return (
    <>
      {Array.from({length: 7}).map((_, i) => {
        const ang = (i / 7) * Math.PI * 2 + random(`d${t0}${i}`);
        const r = (0.1 + a * 0.9) * w * (0.6 + random(`r${i}${t0}`) * 0.6);
        return <mesh key={i} position={[foot[0] + Math.cos(ang) * r, foot[1] + 0.05 + a * 0.5 * random(`h${i}`), foot[2] + Math.sin(ang) * r * 0.6]} scale={[0.12 + a * 0.3, 0.12 + a * 0.3, 0.12 + a * 0.3]}><sphereGeometry args={[1, 8, 8]} /><meshBasicMaterial color="#E6D3B2" transparent opacity={0.55 * (1 - a / 0.9)} depthWrite={false} /></mesh>;
      })}
    </>
  );
};

// a part lowered on a red crane cable: lands with a small upward rebound, then the hook rises away
const Drop: React.FC<{t: number; t0: number; dur: number; h: number; anchor: V3; foot: V3; w?: number; children: React.ReactNode}> = ({t, t0, dur, h, anchor, foot, w = 0.6, children}) => {
  if (t < t0 - 0.05) return null;
  const off = dropOff(t, t0, dur, h);
  const landed = t - (t0 + dur);
  const rise = landed > 0.5 ? Math.pow(landed - 0.5, 2) * 16 : 0;
  return (
    <>
      <group position={[0, off, 0]}>
        {children}
        {rise < 14 ? (
          <group position={[anchor[0], anchor[1] + rise, anchor[2]]}>
            <mesh><torusGeometry args={[0.1, 0.028, 8, 16]} /><meshStandardMaterial color="#222" metalness={0.6} roughness={0.4} /></mesh>
            <mesh position={[0, 0.16, 0]}><boxGeometry args={[0.2, 0.12, 0.12]} /><meshStandardMaterial color="#F2C21B" roughness={0.5} /></mesh>
            <Bar a={[0, 0.2, 0]} b={[0, 18, 0]} r={0.012} color="#1c1c1c" />
          </group>
        ) : null}
      </group>
      <Dust foot={foot} t={t} t0={t0 + dur} w={w} />
    </>
  );
};

const Crane: React.FC<{t: number}> = ({t}) => {
  const [mx, mz] = H.crane.mast, jy = H.crane.jib_y;
  return (
    <group position={[mx, 0, mz]}>
      <mesh position={[0, 0.25, 0]}><boxGeometry args={[1.3, 0.5, 1.0]} /><meshStandardMaterial color="#B3261E" roughness={0.6} /></mesh>
      {[-0.28, 0.28].map((x) => [-0.28, 0.28].map((z) => <mesh key={`${x}${z}`} position={[x, jy / 2, z]}><boxGeometry args={[0.07, jy, 0.07]} /><meshStandardMaterial color="#D13A2E" roughness={0.5} /></mesh>))}
      {Array.from({length: 14}).map((_, i) => <mesh key={i} position={[0, 0.7 + i * 0.5, 0.29]} rotation={[0, 0, i % 2 ? 0.7 : -0.7]}><boxGeometry args={[0.04, 0.8, 0.04]} /><meshStandardMaterial color="#D13A2E" /></mesh>)}
      <mesh position={[2.0, jy, 0.1]}><boxGeometry args={[4.4, 0.22, 0.3]} /><meshStandardMaterial color="#C7332A" roughness={0.5} /></mesh>
      <mesh position={[-0.9, jy + 0.05, 0.1]}><boxGeometry args={[0.8, 0.5, 0.6]} /><meshStandardMaterial color="#6e6e6e" roughness={0.7} /></mesh>
    </group>
  );
};

const projectPt = (p: V3, cam: {pos: V3; look: V3}, W = 1080, Hh = 1920): [number, number] => {
  const f = new THREE.Vector3(...cam.look).sub(new THREE.Vector3(...cam.pos)).normalize();
  const r = new THREE.Vector3().crossVectors(f, new THREE.Vector3(0, 1, 0)).normalize();
  const u = new THREE.Vector3().crossVectors(r, f);
  const v = new THREE.Vector3(...p).sub(new THREE.Vector3(...cam.pos));
  const zc = v.dot(f), th = Math.tan((H.camera.fov * Math.PI) / 360);
  return [((v.dot(r) / (zc * th * (W / Hh))) * 0.5 + 0.5) * W, (0.5 - (v.dot(u) / (zc * th)) * 0.5) * Hh];
};

type CalloutDef = {ev: string; at: V3; text: string; bad?: boolean; dx?: number; dy?: number};
const CALLOUTS: CalloutDef[] = [
  {ev: 'start', at: [0, 3.0, 0], text: 'ONE PUMP'},
  {ev: 'flood', at: [-1.5, 2.6, -1.5], text: 'LUNGS FLOODING', bad: true},
  {ev: 'wall', at: [-0.04, 1.8, -0.2], text: 'NEW WALL'},
  {ev: 'back', at: [-0.8, 2.2, 0], text: 'BACKFLOW', bad: true},
  {ev: 'valves', at: [-1.0, 2.95, 0], text: 'ONE-WAY DOORS'},
  {ev: 'flip', at: [0.95, 2.98, 0], text: 'DOOR FLIPS!', bad: true},
  {ev: 'strings', at: [0.95, 2.3, -0.2], text: 'HEART STRINGS'},
  {ev: 'starve', at: [1.45, 1.1, 0.05], text: 'MUSCLE STARVING', bad: true},
  {ev: 'coronary', at: [0.9, 0.85, 0.05], text: 'CORONARY ARTERIES'},
  {ev: 'desync', at: [0, 2.6, 0], text: 'OUT OF SYNC', bad: true},
  {ev: 'node', at: [-1.0, 3.72, 0], text: 'PACEMAKER'},
];

const CalloutLayer: React.FC<{t: number; ev: Record<string, number>; cam: {pos: V3; look: V3}; sc: number}> = ({t, ev, cam, sc}) => {
  return (
    <>
      {CALLOUTS.map((c) => {
        const t0 = (ev[c.ev] ?? 1e9) + 0.25, a = t - t0;
        if (a < 0 || a > 2.7) return null;
        const pop = a < 0.35 ? back(a / 0.35) : 1;
        const out = a > 2.35 ? 1 - (a - 2.35) / 0.35 : 1;
        const [ax, ay] = projectPt(c.at, cam);
        if (ax < -50 || ax > 1130 || ay < -50 || ay > 1970) return null;
        const left = ax > 540;
        const px = Math.min(1020, Math.max(60, ax + (left ? -170 : 170))), py = Math.max(250, Math.min(1250, ay - 120));
        const col = c.bad ? '#C0392B' : '#1F7A4D';
        return (
          <div key={c.ev} style={{position: 'absolute', left: 0, top: 0, width: 1080 * sc, height: 1920 * sc, opacity: out, pointerEvents: 'none'}}>
            <svg width={1080 * sc} height={1920 * sc} style={{position: 'absolute', left: 0, top: 0}}>
              <line x1={px * sc} y1={py * sc} x2={(px + (ax - px) * pop) * sc} y2={(py + (ay - py) * pop) * sc} stroke="#FFF7E6" strokeWidth={5 * sc} strokeLinecap="round" />
              <circle cx={ax * sc} cy={ay * sc} r={(12 + 10 * Math.sin(a * 8) * Math.sin(a * 8)) * sc * pop} fill="none" stroke={col} strokeWidth={5 * sc} />
              <circle cx={ax * sc} cy={ay * sc} r={9 * sc * pop} fill="#FFF7E6" />
            </svg>
            <div style={{position: 'absolute', left: px * sc, top: py * sc, transform: `translate(-50%,-50%) scale(${pop})`, background: '#FFF7E6', color: '#3b2412', borderLeft: `${14 * sc}px solid ${col}`, borderRadius: 22 * sc, padding: `${14 * sc}px ${28 * sc}px`, fontFamily: FONTS['Inter'], fontWeight: 800, fontSize: 40 * sc, letterSpacing: 1.5 * sc, whiteSpace: 'nowrap', boxShadow: `0 ${8 * sc}px ${22 * sc}px rgba(60,30,10,0.4)`}}>{c.text}</div>
          </div>
        );
      })}
    </>
  );
};

const Counter: React.FC<{t: number; t0: number; t1: number; target: number; unit: string; top: number; sc: number}> = ({t, t0, t1, target, unit, top, sc}) => {
  if (t < t0 || t > t1) return null;
  const a = t - t0, v = Math.round(ease(a / 1.5) * target), fs = Math.min(150, 940 / (target.toLocaleString('en-US').length * 0.62)), pop = a < 0.3 ? back(a / 0.3) : 1, out = t1 - t < 0.3 ? (t1 - t) / 0.3 : 1;
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: top * sc, textAlign: 'center', transform: `scale(${pop})`, opacity: out, fontFamily: FONTS['Inter'], color: '#FFF7E6', textShadow: '0 5px 14px rgba(50,20,5,0.8)'}}>
      <div style={{fontWeight: 900, fontSize: fs * sc, lineHeight: 1, letterSpacing: -2 * sc}}>{v.toLocaleString('en-US')}</div>
      <div style={{fontWeight: 800, fontSize: 46 * sc, letterSpacing: 6 * sc, marginTop: 6 * sc}}>{unit}</div>
    </div>
  );
};

const FollowCard: React.FC<{t: number; t0: number; t1: number; sc: number}> = ({t, t0, t1, sc}) => {
  if (t < t0 || t > t1) return null;
  const a = t - t0, pop = a < 0.45 ? back(a / 0.45) : 1, glow = 0.5 + 0.5 * Math.sin(a * 6);
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: 250 * sc, display: 'flex', justifyContent: 'center', transform: `scale(${pop})`}}>
      <div style={{background: '#FFF7E6', borderRadius: 60 * sc, padding: `${28 * sc}px ${52 * sc}px`, textAlign: 'center', boxShadow: `0 0 ${(30 + 30 * glow) * sc}px rgba(255,120,60,0.7), 0 ${10 * sc}px ${28 * sc}px rgba(60,30,10,0.45)`, fontFamily: FONTS['Inter']}}>
        <div style={{fontWeight: 900, fontSize: 70 * sc, color: '#B3261E', letterSpacing: -1 * sc}}>FOLLOW INTEGRITY HOSPITAL</div>
        <div style={{fontWeight: 700, fontSize: 40 * sc, color: '#3b2412', marginTop: 6 * sc}}>for more content like this</div>
      </div>
    </div>
  );
};

const FLASH = ['wall', 'valves', 'flip', 'strings', 'coronary', 'node', 'closer'];

export const HeartCutaway: React.FC<HeartProps> = ({ev, caps, logo, cap_bottom = 262}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;
  const sc = width / 1080;
  const E = (n: string) => ev[n] ?? 1e9;
  const cam = camAt(t, ev);

  const single = t < E('wall') + 0.55;
  const singleVis = single ? 1 - smooth((t - E('wall')) / 0.55) : 0;
  const twoVis = t >= E('wall') ? grow(t, E('wall') + 0.15, 0.8) : 0;
  const flood = ease((t - E('flood')) / 3.2) * (1 - ease((t - E('two')) / 1.6) * 0.9) * M.lung_water;
  const pressure = t < E('two') ? 1 : 0.25;
  const desync = t >= E('desync') && t < E('node');
  const starve = ease((t - E('starve')) / 1.2) * (1 - ease((t - E('coronary') - 0.4) / 1.5));
  const vine = ease((t - E('coronary')) / 1.8);
  const nodeOn = t >= E('node') + 0.9;
  const strings = ease((t - E('strings')) / 1.0);
  const flipOn = t >= E('flip') && t < E('strings') + 0.6;
  const ordered = t >= E('node') + 0.9 || t < E('desync');

  const L = H.loads as {id: string; ev: string; lead: number; dur: number; h: number; stagger?: number}[];
  const ld = (id: string) => L.find((x) => x.id === id)!;
  const t0Of = (id: string, k = 0) => E(ld(id).ev) - ld(id).lead + k * (ld(id).stagger ?? 0);
  const atriaT0 = t0Of('atria');
  const valvesVisT = t0Of('valves') - 0.05;

  const phA = ordered ? 0 : 0.37, phV = ordered ? 0.2 : 0.71;
  const jit = desync ? Math.sin(t * 1.7) * 0.15 : 0;
  const pLV = squeeze(cyc(t, phV + jit)) * (1 - 0.45 * starve);
  const pRV = squeeze(cyc(t, ordered ? phV : 0.12 + jit)) * (1 - 0.4 * starve);
  const pRA = squeeze(cyc(t, phA)), pLA = squeeze(cyc(t, ordered ? phA : 0.55));
  const pSingle = squeeze(cyc(t, 0));
  const lungSwell = 0.1 * flood + (single ? 0.05 * pSingle * pressure : 0.015 * pLV);

  const cutLV = new THREE.Color('#EDB39B').lerp(new THREE.Color('#6B5766'), starve).getStyle();
  const cutRV = new THREE.Color('#EDB39B').lerp(new THREE.Color('#6B5766'), starve * 0.8).getStyle();
  const pipeColor = t < E('two') ? '#D8322B' : '#3F6FC4';

  const av = (pv: number) => M.flap_open * (1 - pv) + (flipOn ? M.flap_flip * pv * (1 - strings) : 0);
  const art = (pv: number) => M.flap_open * 1.3 * pv;
  const aV: Record<string, number> = {tri: av(pRV), mit: av(pLV), pul: art(pRV), aor: art(pLV)};

  // blood cells + flow arrows
  const cells: React.ReactNode[] = [];
  const pathR = useMemo(() => curveOf([[-1.25, 3.5, -0.1], [-1.0, 2.95, 0], [-0.85, 2.0, -0.1], [-0.55, 2.4, 0], [-0.35, 2.62, 0], [-0.35, 3.3, 0.1], [-0.2, 3.95, 0.1], [0.3, 4.15, 0.05]]), []);
  const pathL = useMemo(() => curveOf([[1.3, 3.5, -0.1], [0.95, 2.98, 0], [0.95, 2.0, -0.1], [0.65, 2.55, 0], [0.45, 2.84, 0], [0.4, 3.7, -0.1], [0.15, 4.5, -0.15], [-0.35, 4.75, -0.2], [-0.6, 4.2, -0.25]]), []);
  const pathS = useMemo(() => curveOf([[0.0, 1.0, 0.05], [0.0, 2.0, 0.05], [0.1, 2.85, 0.0], [0.4, 3.7, -0.1], [0.15, 4.5, -0.15], [-0.35, 4.75, -0.2], [-0.6, 4.2, -0.25]]), []);
  const sl = t >= E('back') && t < E('valves') + 0.4;
  const u0 = t >= atriaT0 + 1.0 ? 0 : 0.28;
  const mode: 'fwd' | 'slosh' = sl ? 'slosh' : 'fwd';
  const cellMesh = (key: string, p: THREE.Vector3, col: string, em: string) => <mesh key={key} position={[p.x, p.y, p.z]} scale={[0.11, 0.11, 0.06]} rotation={[0.3, 0, 0]}><sphereGeometry args={[1, 10, 8]} /><meshStandardMaterial color={col} emissive={em} emissiveIntensity={0.5} roughness={0.4} /></mesh>;
  for (let i = 0; i < 16; i++) {
    if (single) cells.push(cellMesh(`s${i}`, pathS.getPoint(Math.min(0.999, flowU(i, 16, t, 0.22, 0, 'fwd'))), '#E33A2C', '#8c1d14'));
    else {
      cells.push(cellMesh(`r${i}`, pathR.getPoint(Math.min(0.999, flowU(i, 16, t, 0.2, u0, mode))), '#4B72D8', '#1a2f74'));
      cells.push(cellMesh(`l${i}`, pathL.getPoint(Math.min(0.999, flowU(i + 3, 16, t, 0.2, u0, mode))), '#E33A2C', '#8c1d14'));
    }
  }
  const arrows: React.ReactNode[] = [];
  if (!single && !sl) {
    [[pathR, '#9CC3FF'], [pathL, '#FFB3A8']].forEach(([pth, col], pi) => {
      for (let i = 0; i < 3; i++) {
        const u = 0.62 + (((t * 0.25 + i / 3) % 1) * 0.36);
        const p = (pth as THREE.CatmullRomCurve3).getPoint(u), tg = (pth as THREE.CatmullRomCurve3).getTangent(u);
        const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), tg);
        arrows.push(<mesh key={`ar${pi}${i}`} position={[p.x, p.y, p.z + 0.2]} quaternion={q}><coneGeometry args={[0.11, 0.3, 8]} /><meshBasicMaterial color={col as string} /></mesh>);
      }
    });
  }

  const nodePath = useMemo(() => curveOf(H.node.path), []);
  const nodeT = E('node') + 0.9;
  const sparkU = nodeOn ? ((t - nodeT) * 0.9) % 1.4 : 0;
  const sparkP = nodePath.getPoint(Math.min(1, sparkU / 1.0));
  const nodeGlow = nodeOn ? 0.7 + 0.5 * pRA : 0;
  const sg = H.plinth.size;
  const layers: [number, number, string, number][] = [[0, 0.25, '#C9A163', 0], [-0.25, 0.35, '#A0732F', -0.12], [-0.6, 0.3, '#875E42', 0.1], [-0.9, 0.3, '#5A3D23', -0.06]];
  const strata: [number, number, string][] = [[9, 1.4, '#E8C58E'], [7.7, 1.2, '#D9A768'], [6.6, 1.0, '#C8915A'], [5.6, 1.2, '#E2BB82'], [4.4, 1.2, '#B98350'], [3.2, 1.2, '#D6A468'], [2.0, 1.2, '#C18A55'], [0.8, 1.2, '#E0B27A'], [-0.5, 1.4, '#A87648']];
  const S = M.septum;
  const sepT0 = t0Of('septum');
  const wave = [E('wall') + 0.4 + ld('septum').dur, valvesVisT + 1.4, nodeT].some((x) => t > x && t < x + 2.2) ? 1 : 0;
  const flashOf = FLASH.map((k) => (t - (E(k) - 0.08)) / 0.7).find((a) => a >= 0 && a <= 1);

  return (
    <AbsoluteFill style={{background: 'linear-gradient(180deg, #8FC1E8 0%, #F2D9B0 38%, #E2B07D 100%)'}}>
      <ThreeCanvas width={width} height={height} shadows camera={{fov: H.camera.fov, position: cam.pos, near: 0.1, far: 80}} style={{position: 'absolute', inset: 0}}>
        <Rig pos={cam.pos} look={cam.look} />
        <fog attach="fog" args={['#E5BC8E', 26, 52]} />
        <ambientLight intensity={0.7} />
        <directionalLight position={[6, 10, 7]} intensity={2.4} color="#FFE3BC" castShadow shadow-mapSize-width={2048} shadow-mapSize-height={2048} shadow-camera-left={-7} shadow-camera-right={7} shadow-camera-top={8} shadow-camera-bottom={-3} shadow-camera-near={1} shadow-camera-far={30} shadow-bias={-0.0006} />
        <directionalLight position={[-6, 3, 4]} intensity={0.8} color="#BFD3FF" />
        <pointLight position={[0, 2.5, 6]} intensity={0.9} color="#fff0dd" distance={16} />
        {nodeOn ? <pointLight position={H.node.sa as V3} intensity={2.4 * nodeGlow} distance={4} color="#FFD84A" /> : null}

        {/* sandstone strata backdrop and ground block */}
        {strata.map(([y, h, col], i) => <mesh key={`st${i}`} position={[0, y, -6.5]} receiveShadow><boxGeometry args={[34, h, 1]} /><meshStandardMaterial color={col} roughness={0.95} /></mesh>)}
        {layers.map(([y, h, col, dx], i) => (
          <mesh key={i} position={[dx, y - h / 2, 0]} receiveShadow castShadow>
            <boxGeometry args={[sg[0] - Math.abs(dx) * 0.5, h, sg[2]]} />
            <meshStandardMaterial color={col} roughness={0.95} />
          </mesh>
        ))}
        <Crane t={t} />
        {(H.pedestals as {id: string; x: number; z: number; w: number; d: number; supports: ChKey}[]).map((p) => {
          const vis = Math.min(1, p.supports === 'single' ? singleVis : twoVis);
          if (vis <= 0.001) return null;
          const top = bottomOf(p.supports);
          return <mesh key={p.id} position={[p.x, (top * vis) / 2, p.z]} scale={[1, vis, 1]} castShadow receiveShadow><boxGeometry args={[p.w, top, p.d]} /><meshStandardMaterial color="#B9A184" roughness={0.9} /></mesh>;
        })}

        <Chamber k="single" vis={singleVis} pulse={pSingle} cut="#EDB39B" />
        <Chamber k="rv" vis={twoVis} pulse={pRV} cut={cutRV} inner="#C95A66" outer="#8F2A38" />
        <Chamber k="lv" vis={twoVis} pulse={pLV} cut={cutLV} />
        {/* atria are lowered onto the ventricles by the crane */}
        <Drop t={t} t0={atriaT0} dur={ld('atria').dur} h={ld('atria').h} anchor={[0, 4.3, 0.3]} foot={[0, 2.9, 0.4]} w={1.3}>
          <Chamber k="ra" vis={1} pulse={pRA} cut="#EDB39B" inner="#C95A66" outer="#8F2A38" />
          <Chamber k="la" vis={1} pulse={pLA} cut="#EDB39B" />
        </Drop>
        {/* the new wall is lowered into place */}
        <Drop t={t} t0={sepT0} dur={ld('septum').dur} h={ld('septum').h} anchor={[S.x, S.y1 + 0.3, 0.1]} foot={[S.x, S.y0, 0.1]} w={0.7}>
          <mesh position={[S.x, (S.y0 + S.y1) / 2, (S.z0 + S.z1) / 2]} castShadow><boxGeometry args={[S.w, S.y1 - S.y0, S.z1 - S.z0]} /><meshStandardMaterial color="#EDB39B" roughness={0.7} /></mesh>
        </Drop>
        {/* four doors, each on its own cable */}
        {Object.keys(V).map((v, k) => (
          <Drop key={v} t={t} t0={t0Of('valves', k)} dur={ld('valves').dur} h={ld('valves').h} anchor={[V[v].c[0], V[v].c[1] + 0.5, V[v].c[2]]} foot={[V[v].c[0], V[v].c[1], V[v].c[2]]} w={0.4}>
            <Valve v={v} vis={1} a={aV[v]} />
          </Drop>
        ))}
        {(H.posts as {id: string; valve: string; flap: number; tip: V3}[]).map((p) => {
          if (strings <= 0.001) return null;
          const from = flapTip(p.valve, p.flap, aV[p.valve]);
          const to: V3 = [from[0] + (p.tip[0] - from[0]) * strings, from[1] + (p.tip[1] - from[1]) * strings, from[2] + (p.tip[2] - from[2]) * strings];
          return (
            <group key={p.id}>
              <Bar a={from} b={to} r={0.018} color="#F8F2E4" />
              {strings > 0.05 ? <Bar a={[p.tip[0], p.tip[1], wallZ(p.valve === 'tri' ? 'rv' : 'lv', p.tip[0], p.tip[1])]} b={p.tip} r={M.post_r} color="#D98A78" /> : null}
              {strings > 0.05 ? <mesh position={p.tip}><sphereGeometry args={[M.post_r * 1.25, 12, 10]} /><meshStandardMaterial color="#D98A78" roughness={0.6} /></mesh> : null}
            </group>
          );
        })}
        <mesh geometry={tube('aorta', H.vessels.aorta, 0.2)} castShadow><meshStandardMaterial color="#D8322B" roughness={0.45} /></mesh>
        <mesh geometry={tube('pa', H.vessels.pa, 0.17)} castShadow><meshStandardMaterial color={pipeColor} roughness={0.45} /></mesh>
        {H.lung_pipes.map((lp, i) => <mesh key={i} geometry={tube(`lp${i}`, lp, 0.1)}><meshStandardMaterial color={pipeColor} roughness={0.45} /></mesh>)}
        {t > atriaT0 + 0.6 ? <mesh geometry={tube('svc', H.vessels.svc, 0.17)}><meshStandardMaterial color="#3F6FC4" roughness={0.45} /></mesh> : null}
        {vine > 0.02 ? Object.entries(VINES).map(([k, pts]) => {
          const g = partialTube(k, pts, 0.05, vine);
          return g ? <mesh key={k} geometry={g}><meshStandardMaterial color="#E8453C" roughness={0.4} emissive="#7a1510" emissiveIntensity={0.35} /></mesh> : null;
        }) : null}
        {/* pacemaker: lowered by crane, then it fires */}
        <Drop t={t} t0={t0Of('node')} dur={ld('node').dur} h={ld('node').h} anchor={[H.node.sa[0], H.node.sa[1] + 0.4, H.node.sa[2]]} foot={H.node.sa as V3} w={0.3}>
          <mesh position={H.node.sa as V3} scale={[1 + 0.5 * pRA * (nodeOn ? 1 : 0), 1 + 0.5 * pRA * (nodeOn ? 1 : 0), 1 + 0.5 * pRA * (nodeOn ? 1 : 0)]}><sphereGeometry args={[0.11, 16, 12]} /><meshStandardMaterial color="#FFE066" emissive="#FFC400" emissiveIntensity={nodeOn ? 2.4 : 1.0} /></mesh>
        </Drop>
        {nodeOn ? (
          <>
            {(() => {
              const g = partialTube('nodeline', H.node.path, 0.03, Math.min(1, sparkU / 1.0));
              return g ? <mesh geometry={g}><meshStandardMaterial color="#FFE066" emissive="#FFC400" emissiveIntensity={1.8} /></mesh> : null;
            })()}
            {sparkU < 1.1 ? <mesh position={[sparkP.x, sparkP.y, sparkP.z]}><sphereGeometry args={[0.14, 14, 12]} /><meshStandardMaterial color="#FFF3B0" emissive="#FFD84A" emissiveIntensity={3} /></mesh> : null}
          </>
        ) : null}
        <Lung id="lung_l" water={flood} swell={lungSwell} t={t} />
        <Lung id="lung_r" water={flood} swell={lungSwell} t={t} />
        {cells}
        {arrows}
        {Array.from({length: 26}).map((_, i) => <mesh key={`m${i}`} position={[(random(`mx${i}`) - 0.5) * 9 + Math.sin(t * 0.3 + i) * 0.4, 0.5 + ((random(`my${i}`) * 7 + t * 0.25) % 7), 1.5 + random(`mz${i}`) * 2]} scale={[0.035, 0.035, 0.035]}><sphereGeometry args={[1, 6, 6]} /><meshBasicMaterial color="#FFF3D6" transparent opacity={0.5} /></mesh>)}
        {H.people.map((p) => <Person key={p.id} p={p} t={t} wave={(p.id === 'e3' || p.id === 'e4') && wave ? 1 : 0} />)}
      </ThreeCanvas>

      {/* flash transition between fixes */}
      {flashOf !== undefined ? <AbsoluteFill style={{background: `linear-gradient(105deg, rgba(255,240,200,0) ${flashOf * 160 - 60}%, rgba(255,243,210,0.5) ${flashOf * 160 - 40}%, rgba(255,240,200,0) ${flashOf * 160 - 15}%)`}} /> : null}
      <CalloutLayer t={t} ev={ev} cam={cam} sc={sc} />
      <Counter t={t} t0={E('count')} t1={E('count') + 3.0} target={100000} unit="BEATS EVERY DAY" top={150} sc={sc} />
      <Counter t={t} t0={E('count') + 3.0} t1={E('life') - 0.1} target={7500} unit="LITRES PUMPED A DAY" top={150} sc={sc} />
      <Counter t={t} t0={E('life')} t1={E('closer') + 0.5} target={2500000000} unit="BEATS IN A LIFETIME" top={150} sc={sc} />
      <FollowCard t={t} t0={E('follow')} t1={logo ? logo.t0 : 1e9} sc={sc} />
      <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 560 * sc, background: 'linear-gradient(180deg, rgba(40,20,5,0) 0%, rgba(40,20,5,0.55) 100%)'}} />
      <Captions caps={caps} t={t} sc={sc} bottom={cap_bottom} />
      <div style={{position: 'absolute', right: 40 * sc, top: 190 * sc, fontFamily: FONTS['Montserrat'] ?? FONTS['Inter'], fontWeight: 800, fontSize: 34 * sc, letterSpacing: 2 * sc, color: 'rgba(255,244,226,0.85)', textShadow: '0 2px 4px rgba(60,30,10,0.55)'}}>INTEGRITY HOSPITAL</div>
      {logo && t >= logo.t0 ? <LogoEnd t={t} logo={logo} fps={fps} /> : null}
    </AbsoluteFill>
  );
};

const Captions: React.FC<{caps: HeartCap[]; t: number; sc: number; bottom: number}> = ({caps, t, sc, bottom}) => {
  const c = caps.find((x) => t >= x.t0 && t < x.t1);
  if (!c) return null;
  const k = ease((t - c.t0) / 0.18);
  return (
    <div style={{position: 'absolute', left: 50 * sc, right: 50 * sc, bottom: bottom * sc, textAlign: 'center', fontFamily: FONTS['Inter'], fontWeight: 700, fontSize: 84 * sc, lineHeight: 1.08, letterSpacing: -1 * sc, color: '#FFFFFF', opacity: k, transform: `translateY(${(1 - k) * 14}px)`, textShadow: '0 4px 10px rgba(40,20,5,0.75), 0 0 3px rgba(40,20,5,0.9)'}}>
      {c.text}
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
        <Img src={staticFile(logo.src)} style={{width: 1040, height: 1040, opacity: op, transform: `scale(${0.82 + 0.18 * Math.min(1.08, sp)})`}} />
      </div>
    </AbsoluteFill>
  );
};
