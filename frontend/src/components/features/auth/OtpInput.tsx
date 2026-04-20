import * as React from "react";
import { cn } from "@/lib/utils";

/**
 * OtpInput — 6-digit OTP primitive for Cyphron MFA flows.
 *
 * Per UI-SPEC §Component Spec > OtpInput:
 *  - 6 segments in a row, 44×52px desktop / 40×48px mobile, gap 8px / 4px
 *  - Paste: distributes one digit per segment, focuses segment 6
 *  - Arrow keys navigate without clearing
 *  - Backspace empties current or moves to previous-and-clear if already empty
 *  - Auto-advance on digit entry
 *  - Auto-fires onComplete when all 6 segments filled
 *  - Focused segment: border #84FF00, ring rgba(132,255,0,0.25)
 *  - Error state: border #EF4444, ring rgba(239,68,68,0.20) + shake animation
 *
 * Accessibility:
 *  - role="group" with aria-label "Código de autenticação de 6 dígitos"
 *  - Each input has aria-label "Dígito {n} de 6"
 *  - Tab order: seg1 → seg2 → ... → seg6
 *  - Respects prefers-reduced-motion on shake animation
 */

interface OtpInputProps {
  value: string;
  onChange: (value: string) => void;
  onComplete?: (value: string) => void;
  disabled?: boolean;
  error?: boolean;
  autoFocus?: boolean;
}

export function OtpInput({
  value,
  onChange,
  onComplete,
  disabled = false,
  error = false,
  autoFocus = true,
}: OtpInputProps) {
  const inputsRef = React.useRef<Array<HTMLInputElement | null>>([]);

  // Use a placeholder char ' ' for empty slots so index access is stable; trim on join.
  const digits = value.padEnd(6, " ").slice(0, 6).split("");

  React.useEffect(() => {
    if (autoFocus) {
      inputsRef.current[0]?.focus();
    }
  }, [autoFocus]);

  function emitChange(nextDigits: string[]) {
    const joined = nextDigits.join("").replace(/\s+$/, "");
    onChange(joined);
    // Fire onComplete only when all 6 segments are digits (no spaces)
    if (joined.length === 6 && /^[0-9]{6}$/.test(joined) && onComplete) {
      onComplete(joined);
    }
  }

  function setDigit(index: number, digit: string) {
    const next = digits.slice();
    next[index] = digit;
    emitChange(next);
  }

  function handleChange(index: number, e: React.ChangeEvent<HTMLInputElement>) {
    const v = e.target.value;
    // Ignore non-digit entries entirely (pattern guard)
    if (v && !/^[0-9]$/.test(v)) return;
    setDigit(index, v || " ");
    if (v && index < 5) {
      inputsRef.current[index + 1]?.focus();
    }
  }

  function handleKeyDown(index: number, e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === "Backspace") {
      const current = digits[index];
      if (!current || current === " ") {
        // Empty segment: step back and clear previous
        if (index > 0) {
          inputsRef.current[index - 1]?.focus();
          setDigit(index - 1, " ");
        }
      } else {
        // Filled: just clear current (no focus move)
        setDigit(index, " ");
      }
      e.preventDefault();
    } else if (e.key === "ArrowLeft" && index > 0) {
      inputsRef.current[index - 1]?.focus();
      e.preventDefault();
    } else if (e.key === "ArrowRight" && index < 5) {
      inputsRef.current[index + 1]?.focus();
      e.preventDefault();
    }
  }

  function handlePaste(e: React.ClipboardEvent<HTMLInputElement>) {
    e.preventDefault();
    const raw = e.clipboardData.getData("text") ?? "";
    const pasted = raw.replace(/\D/g, "").slice(0, 6);
    if (!pasted) return;
    onChange(pasted);
    if (pasted.length === 6) {
      inputsRef.current[5]?.focus();
      if (onComplete) onComplete(pasted);
    } else {
      const targetIdx = Math.min(pasted.length, 5);
      inputsRef.current[targetIdx]?.focus();
    }
  }

  return (
    <div
      role="group"
      aria-label="Código de autenticação de 6 dígitos"
      className={cn(
        "flex items-center justify-center gap-2 max-sm:gap-1",
        error && "motion-safe:animate-[shake_180ms_ease-in-out]",
      )}
    >
      {[0, 1, 2, 3, 4, 5].map((idx) => {
        const rawDigit = digits[idx];
        const displayDigit = rawDigit && rawDigit !== " " ? rawDigit : "";
        return (
          <input
            key={idx}
            ref={(el) => {
              inputsRef.current[idx] = el;
            }}
            type="text"
            inputMode="numeric"
            pattern="[0-9]*"
            maxLength={1}
            value={displayDigit}
            onChange={(e) => handleChange(idx, e)}
            onKeyDown={(e) => handleKeyDown(idx, e)}
            onPaste={idx === 0 ? handlePaste : undefined}
            onFocus={(e) => e.target.select()}
            disabled={disabled}
            aria-label={`Dígito ${idx + 1} de 6`}
            aria-invalid={error || undefined}
            autoComplete={idx === 0 ? "one-time-code" : "off"}
            className={cn(
              "w-[44px] h-[52px] max-sm:w-[40px] max-sm:h-[48px]",
              "text-center font-semibold text-[28px] text-[#F8FAFC]",
              "rounded-[0.625rem] transition-all",
              "focus:outline-none",
              "disabled:opacity-50 disabled:cursor-not-allowed",
              error
                ? "border border-[#EF4444] ring-2 ring-[rgba(239,68,68,0.20)]"
                : "border border-[rgba(140,160,220,0.07)] focus:border-[#84FF00] focus:ring-2 focus:ring-[rgba(132,255,0,0.25)]",
            )}
            style={{
              background: "rgba(11,18,33,0.60)",
              fontFamily: "'JetBrains Mono', monospace",
            }}
          />
        );
      })}
    </div>
  );
}
