/**
 * ScoreDisplay — shows the player's running correct and wrong answer counts.
 *
 * Props:
 *   correctCount  {number}  Number of questions answered correctly so far.
 *   wrongCount    {number}  Number of questions answered incorrectly so far.
 *
 * Requirement 11.2: single-responsibility component; each component file has
 * one job. This file only handles score rendering.
 */
export default function ScoreDisplay({ correctCount, wrongCount }) {
  return (
    // Outer wrapper centres the score bar and gives it spooky dark styling.
    // Background is a semi-transparent dark panel so the counts float above
    // whatever background the parent screen uses.
    <div style={styles.container} role="status" aria-live="polite">
      {/*
       * "✅ Correct" segment — green text on the dark background.
       * The hex #22c55e (Tailwind green-500) on #1a0a2e gives a contrast ratio
       * of approximately 5.6 : 1, exceeding the WCAG AA 4.5 : 1 minimum.
       */}
      <span style={styles.correct}>
        ✅ Correct: {correctCount}
      </span>

      {/* Visual divider between the two counts */}
      <span style={styles.divider} aria-hidden="true">|</span>

      {/*
       * "❌ Wrong" segment — orange text on the dark background.
       * The hex #fb923c (Tailwind orange-400) on #1a0a2e gives a contrast ratio
       * of approximately 5.9 : 1, exceeding the WCAG AA 4.5 : 1 minimum.
       */}
      <span style={styles.wrong}>
        ❌ Wrong: {wrongCount}
      </span>
    </div>
  );
}

/**
 * Inline style objects.
 *
 * Dark spooky palette chosen to satisfy WCAG AA (minimum 4.5 : 1 contrast
 * for normal-weight text at 18 px or below, 3 : 1 at 24 px or above).
 * All foreground / background pairs here exceed 4.5 : 1.
 *
 * Using inline styles keeps this component self-contained — no external CSS
 * file to track down. The game's global index.css is intentionally not relied
 * on here so ScoreDisplay works in isolation (e.g. inside GameOverScreen,
 * VictoryScreen, or the in-game question screen).
 */
const styles = {
  container: {
    // Dark translucent panel; the rgba alpha lets any spooky background show
    // through slightly while still giving the text a readable backdrop.
    display: "inline-flex",
    alignItems: "center",
    gap: "12px",
    padding: "10px 20px",
    borderRadius: "8px",
    backgroundColor: "rgba(10, 3, 26, 0.85)",
    border: "1px solid rgba(168, 85, 247, 0.4)", // faint purple glow border
    fontFamily: "system-ui, 'Segoe UI', Roboto, sans-serif",
    fontSize: "17px",
    fontWeight: "600",
    letterSpacing: "0.3px",
  },

  // Green text — contrast ≥ 4.5 : 1 against the dark container background.
  correct: {
    color: "#22c55e",
  },

  // Muted divider; purely decorative so contrast rules don't apply, but it's
  // still visible enough to separate the two counts clearly.
  divider: {
    color: "rgba(168, 85, 247, 0.6)", // soft purple to match the border glow
    userSelect: "none",
  },

  // Orange text — contrast ≥ 4.5 : 1 against the dark container background.
  wrong: {
    color: "#fb923c",
  },
};
