import { useCallback, useEffect, useState } from 'react';

type SkillBridgeIntroProps = {
  onComplete: () => void;
};

export function SkillBridgeIntro({ onComplete }: SkillBridgeIntroProps) {
  const [isExiting, setIsExiting] = useState(false);

  const handleExit = useCallback(() => {
    if (isExiting) return;
    setIsExiting(true);
    setTimeout(onComplete, 820);
  }, [isExiting, onComplete]);

  useEffect(() => {
    const timer = setTimeout(handleExit, 5400);
    return () => clearTimeout(timer);
  }, [handleExit]);

  return (
    <div className={`fixed inset-0 z-50 bg-[#070B14] ${isExiting ? 'animate-exit-aperture' : ''}`}>
      <img
        src="/assets/aistudio/Balancing_Skills_and_Opportunity_ab77bb72.png"
        alt="Bridging student skills and industry demand"
        className="h-full w-full object-cover animate-ken-burns"
      />
      <svg
        viewBox="0 0 1600 900"
        preserveAspectRatio="xMidYMid slice"
        className="pointer-events-none absolute inset-0 h-full w-full"
      >
        <defs>
          <linearGradient id="bridgeGrad" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#38BDF8" />
            <stop offset="50%" stopColor="#F8FAFC" />
            <stop offset="100%" stopColor="#F59E0B" />
          </linearGradient>
        </defs>

        {/* Orbital Globe Ring */}
        <circle
          cx="800"
          cy="260"
          r="248"
          fill="none"
          stroke="#38BDF8"
          strokeWidth="1.2"
          strokeDasharray="10 14"
          className="animate-orbit-slow"
        />

        {/* Skill-to-Demand Bridge Arc & Flowing Signal */}
        <path
          id="bridgePath"
          d="M 642 422 C 700 290, 900 290, 958 422"
          fill="none"
          stroke="url(#bridgeGrad)"
          strokeWidth="2.5"
          className="animate-bridge-arc"
        />
        <circle r="4.5" fill="#7DD3FC">
          <animateMotion dur="2.6s" repeatCount="indefinite">
            <mpath href="#bridgePath" />
          </animateMotion>
        </circle>
      </svg>
    </div>
  );
}
