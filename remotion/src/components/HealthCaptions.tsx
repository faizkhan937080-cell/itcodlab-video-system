// Health30 captions (fork of SaasCaptions; the pill word is chosen by TIME via style.key_at, not by word list): owned remocn caption-core (paging + word states) + a de-blur reveal per word (blur 8px -> 0, opacity 0 -> 1)
// and an emerald-gradient pill with four corner brackets on ONE key word per page. Words not yet spoken stay invisible but keep their space (no reflow).
import React from 'react';
import {AbsoluteFill, interpolate, useVideoConfig} from 'remotion';
import {DEFAULT_HOLD_MS, groupCaptionWords, useCaptions} from '../ext/remocn/caption-core';
import {FONTS} from '../ext/fonts';
import {CaptionDef} from '../lib/captions';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const B = (s: React.CSSProperties) => <div style={{position: 'absolute', width: 18, height: 18, borderColor: '#10B981', borderStyle: 'solid', borderWidth: 0, ...s}} />;

export const HealthCaptions: React.FC<{captions: CaptionDef[]; style: Record<string, any>}> = ({captions, style}) => {
  const {height, width} = useVideoConfig();
  const keyAt: number[] = (style.key_at ?? []).map((x: number) => Math.round(x * 1000));
  const caps = captions.flatMap((c, ci) =>
    (c.words && c.words.length ? c.words : [{text: c.text, start_s: c.start_s, end_s: c.end_s}]).map((w, i) => ({
      text: (ci === 0 && i === 0 ? '' : ' ') + w.text,
      startMs: Math.round(w.start_s * 1000),
      endMs: Math.round(w.end_s * 1000),
      timestampMs: Math.round(((w.start_s + w.end_s) / 2) * 1000),
      confidence: 1,
      ...(i === ((c.words && c.words.length ? c.words.length : 1) - 1) || (c as any).breaks?.includes(i) ? {pageBreakAfter: true} : {}),
    })),
  );
  const st = useCaptions({captions: caps, combineTokensWithinMilliseconds: style.combine_ms ?? 1200, holdMs: style.hold_ms ?? DEFAULT_HOLD_MS});
  if (!st) return null;
  const words = groupCaptionWords(st.tokens);
  // one pill per page: the first key word of the page
  const keyIdx = words.findIndex((w) => keyAt.some((k) => Math.abs(k - w[0].token.fromMs) <= 12));
  const exit = st.endsInSilence ? interpolate(st.untilEndMs, [0, 160], [0, 1], clamp) : 1;
  const yBy = (style.y_by_time ?? []) as {from_s: number; y: number}[];
  const tNow = st.timeMs / 1000;
  const seg = yBy.filter((z) => z.from_s <= tNow).pop();
  const y = seg?.y ?? style.y ?? 0.72;
  const fs = (style.fontSize ?? 88) * (width / 1080);
  return (
    <AbsoluteFill style={{fontFamily: FONTS['Inter'], pointerEvents: 'none'}}>
      <div style={{position: 'absolute', left: 0, right: 0, top: y * height, transform: 'translateY(-50%)', display: 'flex', justifyContent: 'center', opacity: exit}}>
        <div style={{maxWidth: (style.max_width ?? 0.92) * width, textAlign: 'center', fontSize: fs, fontWeight: 800, lineHeight: 1.18, color: '#111827', letterSpacing: -1}}>
          {words.map((w, wi) => {
            const first = w[0].token;
            const p = interpolate(st.timeMs, [first.fromMs - 20, first.fromMs + 260], [0, 1], clamp);
            const isKey = wi === keyIdx;
            const inner = (
              <span style={{display: 'inline-block', opacity: p, filter: `blur(${8 * (1 - p)}px)`, transform: `translateY(${(1 - p) * 10}px)`, color: isKey ? '#FFFFFF' : '#111827'}}>
                {w.map((x) => x.token.text).join('')}
              </span>
            );
            return (
              <span key={wi} style={{display: 'inline-block', marginRight: wi < words.length - 1 ? fs * 0.26 : 0}}>
                {isKey ? (
                  <span style={{position: 'relative', display: 'inline-block', padding: `0 ${fs * 0.22}px`, margin: '0 4px', borderRadius: fs * 0.26,
                    background: `linear-gradient(100deg, rgba(6,95,70,${p}), rgba(52,211,153,${p}))`, boxShadow: p > 0.5 ? '0 8px 24px rgba(16,185,129,0.35)' : undefined}}>
                    {inner}
                    <span style={{opacity: p, position: 'absolute', inset: -12}}>
                      {B({left: 0, top: 0, borderLeftWidth: 5, borderTopWidth: 5})}
                      {B({right: 0, top: 0, borderRightWidth: 5, borderTopWidth: 5})}
                      {B({left: 0, bottom: 0, borderLeftWidth: 5, borderBottomWidth: 5})}
                      {B({right: 0, bottom: 0, borderRightWidth: 5, borderBottomWidth: 5})}
                    </span>
                  </span>
                ) : inner}
              </span>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};
