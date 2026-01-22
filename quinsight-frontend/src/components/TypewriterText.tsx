import { useState, useEffect, useRef } from "react";

interface TypewriterTextProps {
  text: string;
  speed?: number; // ms per character
  className?: string;
  onComplete?: () => void;
  skipAnimation?: boolean; // If true, display text immediately without animation
}

export function TypewriterText({
  text,
  speed = 10,
  className = "",
  onComplete,
  skipAnimation = false
}: TypewriterTextProps) {
  const [displayedText, setDisplayedText] = useState(skipAnimation ? text : "");
  const previousTextRef = useRef(skipAnimation ? text : "");
  const completedRef = useRef(skipAnimation);

  useEffect(() => {
    // If skipAnimation is true, display text immediately
    if (skipAnimation) {
      setDisplayedText(text);
      previousTextRef.current = text;
      completedRef.current = true;
      return;
    }

    if (!text) {
      setDisplayedText("");
      previousTextRef.current = "";
      completedRef.current = false;
      return;
    }

    // If text is the same as before and we've completed, don't re-animate
    if (text === previousTextRef.current && completedRef.current) {
      return;
    }

    // If new text starts with what we've already displayed, continue from there
    if (text.startsWith(displayedText)) {
      const startIndex = displayedText.length;

      if (startIndex < text.length) {
        const timer = setTimeout(() => {
          setDisplayedText(text.slice(0, startIndex + 1));
        }, speed);

        return () => clearTimeout(timer);
      } else {
        // Completed typing
        if (!completedRef.current) {
          completedRef.current = true;
          previousTextRef.current = text;
          onComplete?.();
        }
      }
    } else {
      // Text changed completely, reset
      setDisplayedText("");
      completedRef.current = false;
    }
  }, [text, displayedText, speed, onComplete]);

  // Show cursor while typing
  const isTyping = displayedText.length < text.length;

  return (
    <span className={className}>
      {displayedText}
      {isTyping && (
        <span className="inline-block w-0.5 h-4 bg-current animate-pulse ml-0.5" />
      )}
    </span>
  );
}
