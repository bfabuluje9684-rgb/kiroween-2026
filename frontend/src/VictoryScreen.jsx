import WeakSpotsSummary from './WeakSpotsSummary'

/**
 * VictoryScreen — shown after the player finishes all questions without
 * Franky reaching Stage 5.
 *
 * Props:
 *   correctCount  {number}    Questions answered correctly.
 *   wrongCount    {number}    Questions answered incorrectly.
 *   missedTopics  {string[]}  Ordered list of missed topic keys (may be empty).
 *   onPlayAgain   {Function}  Called when the player clicks Play Again.
 *
 * Requirement 11.2: single-responsibility component; this file only renders
 * the victory screen and delegates the topic summary to WeakSpotsSummary.
 */
export default function VictoryScreen({
  correctCount,
  wrongCount,
  missedTopics = [],
  onPlayAgain,
}) {
  return (
    <div style={styles.container}>
      {/* Congratulatory message (Req 6.2) */}
      <h1 style={styles.heading}>🎉 You survived! Franky is defeated!</h1>
      <p style={styles.subheading}>
        You answered every question and kept Franky from rising.
      </p>

      {/* Final score: correct and wrong counts (Req 6.3) */}
      <p style={styles.score} role="status">
        <span style={styles.correct}>✅ Correct: {correctCount}</span>
        <span style={styles.divider} aria-hidden="true"> | </span>
        <span style={styles.wrong}>❌ Wrong: {wrongCount}</span>
      </p>

      {/*
       * Weak-spots summary (Req 15.5, 15.6). With zero wrong answers,
       * missedTopics is empty and WeakSpotsSummary itself renders the
       * "Franky stayed tiny because there were no weak spots" message,
       * so no special-casing is needed here.
       */}
      <div style={styles.summary}>
        <WeakSpotsSummary missedTopics={missedTopics} />
      </div>

      {/* Restart: App.jsx handles creating a new session and resetting state (Req 6.4) */}
      <button type="button" style={styles.button} onClick={onPlayAgain}>
        Play Again
      </button>
    </div>
  )
}

// Inline styles keep the component self-contained. Colors match the dark
// spooky palette and keep contrast above WCAG AA (4.5 : 1) on #1a0a2e.
const styles = {
  container: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    gap: '16px',
    padding: '32px 20px',
    textAlign: 'center',
    color: '#f3e8ff',
    fontFamily: "system-ui, 'Segoe UI', Roboto, sans-serif",
  },
  heading: { margin: 0, color: '#22c55e' },
  subheading: { margin: 0, fontSize: '18px' },
  score: { margin: 0, fontSize: '20px', fontWeight: 600 },
  correct: { color: '#22c55e' },
  wrong: { color: '#fb923c' },
  divider: { color: 'rgba(168, 85, 247, 0.6)' },
  summary: { maxWidth: '520px', fontSize: '17px' },
  button: {
    padding: '12px 28px',
    fontSize: '18px',
    fontWeight: 700,
    borderRadius: '8px',
    border: 'none',
    cursor: 'pointer',
    backgroundColor: '#fb923c',
    color: '#1a0a2e',
  },
}
