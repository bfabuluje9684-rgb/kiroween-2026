import StitchedMonster from './StitchedMonster.jsx';
import WeakSpotsSummary from './WeakSpotsSummary.jsx';

/**
 * GameOverScreen — shown after the player clicks Continue on the Stage 5 result.
 *
 * Props:
 *   correctCount   {number}    Number of correct answers.
 *   wrongCount     {number}    Number of wrong answers.
 *   totalQuestions {number}    Total questions attempted (correct + wrong).
 *   missedTopics   {string[]}  Topic keys of wrong answers, in the order missed.
 *   onPlayAgain    {function}  Called when the player clicks Play Again.
 *
 * Requirements: 5.2, 5.3 (final score and total attempted), 5.4 (Play Again),
 *               15.5 (weak-spots summary), 11.2 (single responsibility).
 */
export default function GameOverScreen({
  correctCount = 0,
  wrongCount = 0,
  totalQuestions,
  missedTopics = [],
  onPlayAgain,
}) {
  // Fall back to correct + wrong if the parent does not pass a total.
  const attempted =
    typeof totalQuestions === 'number' ? totalQuestions : correctCount + wrongCount;

  return (
    <div style={STYLES.panel} role="region" aria-label="Game over">
      {/* ---- Headline ---- */}
      <h2 style={STYLES.title}>Game Over</h2>
      <p style={STYLES.devoured}>Franky has devoured you!</p>

      {/* ---- Franky at Stage 5, with a part for each missed topic ---- */}
      <StitchedMonster frankyStage={5} missedTopics={missedTopics} />

      {/* ---- Final score: correct answers out of questions attempted ---- */}
      <p style={STYLES.score} role="status">
        Final score: {correctCount} correct out of {attempted} attempted
      </p>

      {/* ---- Weak spots (the component handles the empty case itself) ---- */}
      <WeakSpotsSummary missedTopics={missedTopics} />

      {/* ---- Play Again ---- */}
      <button type="button" style={STYLES.button} onClick={onPlayAgain}>
        Play Again
      </button>
    </div>
  );
}

/** Inline styles, matching the dark palette of FeedbackPanel. */
const STYLES = {
  panel: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    gap: '1rem',
    width: '100%',
    maxWidth: '640px',
    margin: '0 auto',
    padding: '2rem',
    borderRadius: '1rem',
    border: '1px solid rgba(248, 113, 113, 0.6)',
    boxShadow: '0 0 32px rgba(248, 113, 113, 0.15)',
    backgroundColor: 'rgba(10, 3, 26, 0.9)',
    boxSizing: 'border-box',
    fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
  },
  title: {
    margin: 0,
    color: '#f87171',
    fontSize: 'clamp(1.8rem, 4vw, 2.4rem)',
    fontWeight: 700,
  },
  devoured: { margin: 0, color: '#e9d5ff', fontSize: '1.1rem' },
  score: { margin: 0, color: '#f3f4f6', fontSize: '1.2rem', fontWeight: 600 },
  button: {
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
