/**
 * FeedbackPanel — shows the result of a submitted answer and a button to move on.
 *
 * Props:
 *   result       {"correct"|"wrong"}  Outcome returned by the backend.
 *   feedback     {string}             Explanation text. May be empty or missing;
 *                                     the panel still works without it.
 *   frankyStage  {number}             Franky's current stage (1–5), already
 *                                     updated by the backend for this answer.
 *   sessionState {string}             "active" | "game_over" | "win".
 *   onNext       {function}           Called when the player clicks the button.
 *                                     The parent decides whether this shows the
 *                                     next question or the end screen.
 *
 * Requirements: 3.3 (result shown before the next question), 3.5 (feedback text
 *               shown; the backend supplies a fallback), 3.6 (feedback is
 *               non-blocking), 4.5 (positive confirmation on a correct answer,
 *               no Franky change), 4.6 (Continue button when a wrong answer
 *               reaches Stage 5), 11.2 (single responsibility).
 */
export default function FeedbackPanel({
  result,
  feedback,
  frankyStage,
  sessionState,
  onNext,
}) {
  const isCorrect = result === 'correct';

  // The button reads "Continue" when the game is ending, either because a wrong
  // answer pushed Franky to Stage 5 ("game_over") or because the last question
  // was answered ("win"). In every other case it reads "Next".
  const buttonLabel =
    sessionState === 'game_over' || sessionState === 'win' ? 'Continue' : 'Next';

  // Feedback is optional. Only render the block when there is non-blank text.
  // The button below is rendered unconditionally, so a missing explanation
  // never blocks the player (Requirement 3.6).
  const hasFeedback = typeof feedback === 'string' && feedback.trim() !== '';

  return (
    <div
      style={{ ...STYLES.panel, ...(isCorrect ? STYLES.panelCorrect : STYLES.panelWrong) }}
      role="region"
      aria-label="Answer result"
    >
      {/* ---- Result headline ---- */}
      {/* role="status" makes screen readers announce the result when it appears. */}
      <h2
        style={{ ...STYLES.result, ...(isCorrect ? STYLES.resultCorrect : STYLES.resultWrong) }}
        role="status"
      >
        {isCorrect ? '✓ Correct!' : '✗ Wrong!'}
      </h2>

      {/* ---- Result detail line ---- */}
      {/*
       * Correct: a positive confirmation and an explicit note that Franky is
       * unchanged (Requirement 4.5). Wrong: tell the player Franky grew,
       * using the stage the backend already applied.
       */}
      {isCorrect ? (
        <p style={STYLES.detail}>Nice work! Franky stays the same size.</p>
      ) : (
        <p style={STYLES.detail}>
          {sessionState === 'game_over'
            ? 'Franky has reached Stage 5 and devoured you!'
            : `Franky grows to Stage ${frankyStage}…`}
        </p>
      )}

      {/* ---- Explanation (optional) ---- */}
      {hasFeedback && <p style={STYLES.feedback}>{feedback}</p>}

      {/* ---- Next / Continue button (always shown) ---- */}
      <button type="button" style={STYLES.button} onClick={onNext}>
        {buttonLabel}
      </button>
    </div>
  );
}

/**
 * Inline styles, matching the dark palette of QuestionCard.
 * Contrast ratios are against the dark panel background (≈ #0a031a).
 */
const STYLES = {
  panel: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'stretch',
    gap: '1rem',
    width: '100%',
    maxWidth: '640px',
    margin: '0 auto',
    padding: '2rem',
    borderRadius: '1rem',
    backgroundColor: 'rgba(10, 3, 26, 0.9)',
    boxSizing: 'border-box',
    fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
  },

  // Green border for correct answers, red for wrong ones.
  panelCorrect: {
    border: '1px solid rgba(74, 222, 128, 0.6)',
    boxShadow: '0 0 32px rgba(74, 222, 128, 0.15)',
  },
  panelWrong: {
    border: '1px solid rgba(248, 113, 113, 0.6)',
    boxShadow: '0 0 32px rgba(248, 113, 113, 0.15)',
  },

  result: {
    margin: 0,
    fontSize: 'clamp(1.4rem, 3vw, 1.9rem)',
    fontWeight: 700,
  },
  // #4ade80 (green-400) on the dark panel ≈ 11 : 1 — exceeds WCAG AA.
  resultCorrect: { color: '#4ade80' },
  // #f87171 (red-400) on the dark panel ≈ 7 : 1 — exceeds WCAG AA.
  resultWrong: { color: '#f87171' },

  // #e9d5ff on the dark panel ≈ 14 : 1.
  detail: {
    margin: 0,
    color: '#e9d5ff',
    fontSize: '1.05rem',
  },

  // Explanation text in off-white (≈ 17 : 1), with an orange accent bar.
  feedback: {
    margin: 0,
    padding: '0.75rem 1rem',
    borderLeft: '3px solid #fb923c',
    color: '#f3f4f6',
    fontSize: '1rem',
    lineHeight: 1.5,
    textAlign: 'left',
  },

  // Dark text (#1a0a2e) on orange (#fb923c) ≈ 7 : 1 — exceeds WCAG AA.
  // Keyboard focus uses the browser's default outline, which is not suppressed.
  button: {
    alignSelf: 'flex-end',
    padding: '0.7rem 1.75rem',
    borderRadius: '0.5rem',
    border: 'none',
    backgroundColor: '#fb923c',
    color: '#1a0a2e',
    fontSize: '1.05rem',
    fontWeight: 700,
    cursor: 'pointer',
  },
};
