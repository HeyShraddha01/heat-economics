"use client";

import type { ReactNode } from "react";
import { AnimatePresence, MotionConfig, motion, useReducedMotion } from "motion/react";

const EASE_OUT = [0.22, 1, 0.36, 1] as const;

export function MotionProvider({ children }: { children: ReactNode }) {
  return <MotionConfig reducedMotion="user">{children}</MotionConfig>;
}

export function Reveal({
  children,
  className,
  delay = 0,
}: {
  children: ReactNode;
  className?: string;
  delay?: number;
}) {
  const reduced = useReducedMotion();
  return (
    <motion.div
      className={className}
      initial={reduced ? { opacity: 1 } : { opacity: 0, y: 10 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.12 }}
      transition={{ duration: reduced ? 0 : 0.28, delay: reduced ? 0 : delay, ease: EASE_OUT }}
    >
      {children}
    </motion.div>
  );
}

export function StateSwap({
  stateKey,
  children,
  className,
}: {
  stateKey: string;
  children: ReactNode;
  className?: string;
}) {
  const reduced = useReducedMotion();
  return (
    <AnimatePresence mode="wait" initial={false}>
      <motion.div
        key={stateKey}
        className={className}
        initial={reduced ? { opacity: 1 } : { opacity: 0, y: 6 }}
        animate={{ opacity: 1, y: 0 }}
        exit={reduced ? { opacity: 1 } : { opacity: 0, y: -4 }}
        transition={{ duration: reduced ? 0 : 0.16, ease: EASE_OUT }}
      >
        {children}
      </motion.div>
    </AnimatePresence>
  );
}

/**
 * Compositor-only horizontal meter animated via scaleX (never width).
 */
export function AnimatedMeter({
  ratio,
  className,
}: {
  ratio: number;
  className?: string;
}) {
  const clamped = Number.isFinite(ratio) ? Math.max(0, Math.min(1, ratio)) : 0;
  return (
    <motion.i
      className={className}
      aria-hidden="true"
      initial={false}
      animate={{ scaleX: clamped }}
      transition={{ type: "spring", stiffness: 320, damping: 32, mass: 0.6 }}
      style={{
        display: "block",
        width: "100%",
        height: "100%",
        transformOrigin: "left center",
      }}
    />
  );
}

/**
 * Compositor-only vertical bar animated via scaleY (never height).
 */
export function AnimatedHeightBar({ ratio }: { ratio: number }) {
  const clamped = Number.isFinite(ratio) ? Math.max(0.04, Math.min(1, ratio)) : 0.04;
  return (
    <motion.i
      aria-hidden="true"
      initial={false}
      animate={{ scaleY: clamped }}
      transition={{ type: "spring", stiffness: 300, damping: 30, mass: 0.6 }}
      style={{
        display: "block",
        width: "100%",
        height: "100%",
        transformOrigin: "bottom center",
      }}
    />
  );
}

export interface SegmentedOption<T extends string> {
  id: T;
  label: string;
  hint?: string;
}

export function SegmentedPillToggle<T extends string>({
  options,
  value,
  onChange,
  layoutId,
  ariaLabel,
}: {
  options: SegmentedOption<T>[];
  value: T;
  onChange: (next: T) => void;
  layoutId: string;
  ariaLabel: string;
}) {
  return (
    <div className="spec-toggle spec-toggle-motion" role="group" aria-label={ariaLabel}>
      {options.map((opt) => {
        const active = opt.id === value;
        return (
          <button
            key={opt.id}
            type="button"
            title={opt.hint}
            className={active ? "is-active" : ""}
            aria-pressed={active}
            onClick={() => onChange(opt.id)}
          >
            {active && (
              <motion.span
                layoutId={layoutId}
                className="spec-toggle-pill"
                aria-hidden="true"
                transition={{ type: "spring", stiffness: 460, damping: 36 }}
              />
            )}
            <span className="spec-toggle-label">{opt.label}</span>
          </button>
        );
      })}
    </div>
  );
}
