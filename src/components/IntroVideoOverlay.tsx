import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Volume2, VolumeX } from 'lucide-react';

interface IntroVideoOverlayProps {
  onComplete: () => void;
}

export const IntroVideoOverlay: React.FC<IntroVideoOverlayProps> = ({ onComplete }) => {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const completedRef = useRef(false);
  const [mutedFallback, setMutedFallback] = useState(false);

  const finishIntro = useCallback(() => {
    if (completedRef.current) return;
    completedRef.current = true;
    onComplete();
  }, [onComplete]);

  useEffect(() => {
    const video = videoRef.current;
    let active = true;

    const startPlayback = async () => {
      if (!video) return;
      try {
        video.muted = false;
        video.volume = 1;
        await video.play();
        if (active) setMutedFallback(false);
      } catch {
        try {
          video.muted = true;
          await video.play();
          if (active) setMutedFallback(true);
        } catch {
          // Safety timer below guarantees transition even if autoplay is blocked
        }
      }
    };

    void startPlayback();

    // Never stall startup longer than 3.8s
    const safetyTimer = window.setTimeout(() => {
      finishIntro();
    }, 3800);

    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Enter' || e.key === ' ' || e.key === 'Escape' || e.key === 'Backspace') {
        e.preventDefault();
        finishIntro();
      }
    };
    window.addEventListener('keydown', onKeyDown);

    return () => {
      active = false;
      window.clearTimeout(safetyTimer);
      window.removeEventListener('keydown', onKeyDown);
      if (video) {
        video.pause();
      }
    };
  }, [finishIntro]);

  const handleUnmute = (e: React.MouseEvent) => {
    e.stopPropagation();
    const video = videoRef.current;
    if (!video) return;
    video.muted = false;
    video.volume = 1;
    setMutedFallback(false);
    void video.play().catch(() => {});
  };

  return (
    <div
      onClick={finishIntro}
      className="w-full h-full relative bg-[#0b0f14] flex items-center justify-center overflow-hidden select-none cursor-pointer"
    >
      <video
        ref={videoRef}
        src="/intro-archr.mp4"
        playsInline
        preload="auto"
        onEnded={finishIntro}
        onError={finishIntro}
        className="w-full h-full object-contain"
      />

      <div className="pointer-events-none absolute inset-x-0 bottom-3 px-4 flex items-center justify-between gap-2">
        {mutedFallback ? (
          <button
            type="button"
            onClick={handleUnmute}
            className="pointer-events-auto flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-[#101826]/85 border border-[#1e89ff]/45 text-[11px] font-bold text-[#e6edf5] hover:brightness-110 transition-all cursor-pointer"
          >
            <VolumeX className="w-3.5 h-3.5 text-[#1e89ff]" />
            <span>Ativar som</span>
          </button>
        ) : (
          <div className="flex items-center gap-1.5 px-2 py-1 rounded-lg bg-black/35 text-[10px] font-semibold text-white/55">
            <Volume2 className="w-3 h-3 text-[#1e89ff]" />
            <span>ARCH R Intro</span>
          </div>
        )}

        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            finishIntro();
          }}
          className="pointer-events-auto px-2.5 py-1 rounded-lg bg-black/55 border border-white/15 text-[11px] font-semibold text-white/80 hover:text-white transition-colors cursor-pointer"
        >
          Pular Intro
        </button>
      </div>
    </div>
  );
};
