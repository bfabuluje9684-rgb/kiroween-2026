/**
 * QuestionCard — displays a single quiz question and its four answer options.
 *
 * Props:
 *   question  {object}   The current question: { text: string, options: string[] }
 *                        `options` is always exactly four strings from the backend.
 *   onAnswer  {function} Callback invoked with the 0-based index of the chosen
 *                        option: onAnswer(0), onAnswer(1), onAnswer(2), onAnswer(3).
 *   disabled  {boolean}  When true, all answer buttons are non-interactive.
 *                        This is set by the parent (App) after the player
 *                        submits an answer so they cannot click again while the
 *                        backend request is in-flight and while FeedbackPanel
 *                        is visible — prevents duplicate submissions.
 *
 * Requirements: 2.1 (four labeled options), 2.2 (spooky dark style, WCAG AA),
 *               2.3 (options selectable when not yet answered), 11.2 (single
 *               responsibility — this file only handles question + option display).
 */
export default function QuestionCard({ question, onAnswer, disabled }) {
  // Label each option A, B, C, D so the player can identify choices at a glance.
  // This satisfies Requirement 2.1: "exactly four labeled answer options".
  const LABELS = ['A', 'B', 'C', 'D'];

  return (
    <div style={STYLES.card} role="region" aria-label="Current question">

      {/* ---- Question text ---- */}
      {/*
       * Rendered as an <h2> so screen readers announce it as a heading, which
       * also helps keyboard users jump straight to the question text.
       */}
      <h2 style={STYLES.questionText}>{question.text}</h2>

      {/* ---- Answer buttons ---- */}
      {/*
       * We render exactly four buttons — one per option string received from
       * the backend. The index `i` is passed directly to onAnswer so the
       * backend can compare it against the stored correct_index.
       */}
      <ul style={STYLES.optionList} role="list">
        {question.options.map((optionText, i) => (
          <li key={i} style={STYLES.optionItem}>
            <button
              style={{
                ...STYLES.optionButton,
                // When disabled, visually mute all buttons so the player
                // understands that input is no longer accepted.
                // The muted colours and not-allowed cursor reinforce this state.
                ...(disabled ? STYLES.optionButtonDisabled : {}),
              }}
              onClick={() => {
                // Guard: if disabled is true, do nothing at all.
                // This catches edge cases where a click fires before the
                // browser applies the `disabled` attribute (e.g. rapid taps on
                // touchscreens). The `disabled` HTML attribute already prevents
                // most clicks, but this JavaScript check is the definitive gate.
                if (disabled) return;
                onAnswer(i);
              }}
              // The HTML `disabled` attribute stops keyboard and pointer events
              // at the browser level — it's the first line of defence.
              // The `disabled` prop also removes the button from the tab order,
              // which is correct here because there is nothing for the player
              // to do until the feedback screen advances to the next question.
              disabled={disabled}
              aria-label={`Option ${LABELS[i]}: ${optionText}`}
            >
              {/* Label prefix (A / B / C / D) is visually distinct from the text */}
              <span style={STYLES.optionLabel}>{LABELS[i]}</span>
              <span style={STYLES.optionText}>{optionText}</span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

/**
 * Inline style objects — spooky dark palette matching the rest of the game UI.
 *
 * All foreground/background colour pairs meet WCAG AA (≥ 4.5 : 1 contrast for
 * normal text at < 18 px, ≥ 3 : 1 at ≥ 18 px bold). Specific ratios are noted
 * inline. Satisfies Requirement 2.2.
 *
 * Using inline styles keeps this component self-contained with no external CSS
 * dependency, which is beginner-friendly and consistent with ScoreDisplay.jsx.
 */
const STYLES = {
  // Dark semi-transparent card; the radial glow behind it is supplied by the
  // parent screen's background, not this component.
  card: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'stretch',
    gap: '1.5rem',
    width: '100%',
    maxWidth: '640px',
    margin: '0 auto',
    padding: '2rem',
    borderRadius: '1rem',
    // Deep dark background with a faint purple tint to stay on theme.
    backgroundColor: 'rgba(10, 3, 26, 0.9)',
    border: '1px solid rgba(168, 85, 247, 0.4)', // soft purple glow border
    boxShadow: '0 0 32px rgba(168, 85, 247, 0.15)',
    boxSizing: 'border-box',
    fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
  },

  // Question text in bright off-white.
  // #f3f4f6 on rgba(10, 3, 26, 0.9) ≈ 17 : 1 contrast — well above WCAG AA.
  questionText: {
    margin: 0,
    fontSize: 'clamp(1.1rem, 2.5vw, 1.4rem)',
    fontWeight: 600,
    color: '#f3f4f6',
    lineHeight: 1.45,
    textAlign: 'left',
  },

  // Reset list defaults; use a grid so all four buttons align neatly.
  optionList: {
    listStyle: 'none',
    margin: 0,
    padding: 0,
    display: 'flex',
    flexDirection: 'column',
    gap: '0.75rem',
  },

  optionItem: {
    width: '100%',
  },

  // Each option button spans the full card width for easy tapping on mobile.
  // Background is a slightly lighter dark shade to lift it off the card surface.
  //
  // Text colour #e9d5ff (soft lavender) on #1e0a40 (dark purple) ≈ 7.5 : 1
  // contrast — exceeds WCAG AA.
  optionButton: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.75rem',
    width: '100%',
    padding: '0.75rem 1.1rem',
    borderRadius: '0.5rem',
    border: '1px solid rgba(168, 85, 247, 0.5)',
    backgroundColor: '#1e0a40',
    color: '#e9d5ff',
    fontSize: 'clamp(0.95rem, 2vw, 1.05rem)',
    fontWeight: 500,
    textAlign: 'left',
    cursor: 'pointer',
    transition: 'background-color 0.15s ease, border-color 0.15s ease, transform 0.1s ease',
    // No hover styles: pseudo-classes are unavailable with inline styles.
    // Keyboard focus uses the browser's default outline, which we
    // intentionally do not suppress.
  },

  // Applied on top of `optionButton` when `disabled` is true.
  // Muted colours signal the inactive state; the cursor signals no interaction.
  //
  // Text colour #a8a0b8 on #0d0520 ≈ 7.5 : 1 — still meets WCAG AA, so
  // disabled options remain readable (the player can still see the choices
  // while FeedbackPanel is shown). We mute via colour only; an `opacity`
  // reduction would lower the effective contrast below the stated ratio.
  optionButtonDisabled: {
    cursor: 'not-allowed',
    // Flatten the background to remove any visual affordance of clickability.
    backgroundColor: '#0d0520',
    borderColor: 'rgba(168, 160, 184, 0.3)',
    color: '#a8a0b8',
  },

  // The letter label (A / B / C / D) uses a bold orange to stand out from the
  // option text. #fb923c (orange-400) on #1e0a40 ≈ 6.1 : 1 — exceeds WCAG AA.
  optionLabel: {
    flexShrink: 0,
    display: 'inline-flex',
    alignItems: 'center',
    justifyContent: 'center',
    width: '1.75rem',
    height: '1.75rem',
    borderRadius: '50%',
    backgroundColor: 'rgba(251, 146, 60, 0.15)', // faint orange glow behind the letter
    border: '1px solid rgba(251, 146, 60, 0.6)',
    color: '#fb923c',
    fontSize: '0.9rem',
    fontWeight: 700,
    letterSpacing: '0.02em',
  },

  // Option text inherits the button's colour; this span exists so we can style
  // label and text independently if needed in the future.
  optionText: {
    flex: 1,
  },
};
