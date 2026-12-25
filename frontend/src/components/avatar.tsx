"use client";

import { useEffect, useRef } from "react";

export type VoiceState = "ready" | "listening" | "processing" | "speaking" | "error";

/** Rosto simples em SVG. A boca acompanha o volume da fala; sem movimento, só muda de expressão. */
export function Avatar({ state, audio, still, label }: {
  state: VoiceState; audio: HTMLAudioElement | null; still: boolean; label: string;
}) {
  const mouth = useRef<SVGEllipseElement>(null);
  useEffect(() => {
    const shape = mouth.current;
    if (!audio || still || state !== "speaking" || !shape) return;
    let frame = 0;
    let context: AudioContext | undefined;
    try {
      context = new AudioContext();
      const analyser = context.createAnalyser();
      analyser.fftSize = 256;
      const source = context.createMediaElementSource(audio);
      source.connect(analyser);
      analyser.connect(context.destination);
      const samples = new Uint8Array(analyser.fftSize);
      const draw = () => {
        analyser.getByteTimeDomainData(samples);
        const level = Math.max(...samples.map(v => Math.abs(v - 128))) / 128;
        shape.setAttribute("ry", String(2 + Math.min(level * 2, 1) * 9));
        frame = requestAnimationFrame(draw);
      };
      draw();
    } catch { /* sem análise de áudio, a boca fica parada */ }
    return () => { cancelAnimationFrame(frame); void context?.close(); };
  }, [audio, state, still]);
  const eyes = state === "listening" ? 7 : state === "processing" ? 2.5 : 5;
  const color = state === "error" ? "var(--bad)" : state === "listening" ? "var(--good)" : "var(--accent)";
  return <svg viewBox="0 0 100 100" className="mx-auto h-28 w-28" role="img" aria-label={label} data-state={state} data-still={still}>
    <rect x="8" y="12" width="84" height="76" rx="30" fill="var(--soft)" stroke={color} strokeWidth="3" />
    <ellipse cx="35" cy="44" rx="5" ry={eyes} fill={color} /><ellipse cx="65" cy="44" rx="5" ry={eyes} fill={color} />
    {state === "error" ? <path d="M38 70 Q50 60 62 70" fill="none" stroke={color} strokeWidth="3" /> :
      <ellipse ref={mouth} cx="50" cy="66" rx="11" ry={state === "speaking" ? 6 : 2} fill={color} />}
  </svg>;
}
