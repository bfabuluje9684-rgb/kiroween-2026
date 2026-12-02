import { useState } from 'react';
import * as api from './api';

// Inline style constants keep all the Halloween theming in one place.
// Using inline styles here means no separate CSS file is required for this
// single-purpose component, and it's easy for a beginner to read and change
// the colours.
const STYLES = {
  // Full-viewport dark background with a subtle radial glow so it feels
  // atmospheric rather than a flat black.
  container: {
    minHeight: '100vh',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    background: 'radial-gradient(ellipse at center, #1a0a2e 0%, #0d0010 100%)',
    fontFamily: "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
    padding: '2rem',
    textAlign: 'center',
  },

  title: {
    fontSize: 'clamp(2rem, 6vw, 4rem)',
    color: '#ff7518', // classic pumpkin orange
    textShadow: '0 0 20px rgba(255, 117, 24, 0.7), 0 0 40px rgba(255, 117, 24, 0.3)',
    marginBottom: '0.5rem',
    letterSpacing: '0.05em',
  },

  subtitle: {
    fontSize: 'clamp(0.9rem, 2.5vw, 1.2rem)',
    color: '#c084fc', // soft purple
    marginBottom: '3rem',
    opacity: 0.85,
  },

  // The Start button uses an orange-to-amber gradient to look like a glowing
  // jack-o'-lantern. It scales up slightly on hover to signal interactivity.
  button: {
    fontSize: '1.25rem',
    padding: '0.85rem 2.5rem',
    borderRadius: '0.5rem',
    border: '2px solid #ff7518',
    background: 'linear-gradient(135deg, #ff7518 0%, #e65c00 100%)',
    color: '#1a0a2e',
    fontWeight: 700,
    cursor: 'pointer',
    letterSpacing: '0.03em',
    boxShadow: '0 0 20px rgba(255, 117, 24, 0.5)',
    transition: 'transform 0.15s ease, box-shadow 0.15s ease',
  },

  // The loading paragraph replaces the button while the POST is in-flight.
  // It uses the same orange colour family so the UI stays consistent.
  loading: {
    fontSize: '1.1rem',
    color: '#ff7518',
    marginTop: '1rem',
    animation: 'pulse 1.4s ease-in-out infinite',
  },

  // The error message is in red so it stands out clearly — the player needs
  // to notice it even on the dark background.
  error: {
    marginTop: '1.5rem',
    padding: '0.75rem 1.5rem',
    borderRadius: '0.5rem',
    background: 'rgba(220, 38, 38, 0.15)',
    border: '1px solid rgba(220, 38, 38, 0.6)',
    color: '#fca5a5', // soft red legible on dark backgrounds
    maxWidth: '28rem',
    fontSize: '0.95rem',
    lineHeight: 1.5,
  },
};

/**
 * StartScreen
 *
 * The first screen the player sees. Its only job is to let the player start
 * a new game by calling the backend to create a session.
 *
 * Props:
 *   onStart(sessionResponse) — called by App once the session is ready;
 *   App then transitions the UI to the question screen.
 */
export default function StartScreen({ onStart }) {
  // `loading` is true while the POST /sessions request is in-flight.
  // We use this flag to swap the button for a "Summoning Franky…" message
  // so the player knows something is happening.
  const [loading, setLoading] = useState(false);

  // `error` holds a human-readable message string if createSession() throws.
  // It is null when there is nothing to show. We display it below the button
  // area so the player can read it and try again without refreshing the page.
  const [error, setError] = useState(null);

  /**
   * handleStart — triggered when the player clicks "Start Game 🎃".
   *
   * Workflow:
   * 1. Flip `loading` to true so the button disappears and the loading message
   *    appears. This prevents double-clicks while the request is in-flight.
   * 2. Clear any previous error so old messages don't linger.
   * 3. Call api.createSession(), which POSTs to /sessions.
   * 4a. On success: hand the response straight to onStart() so App can populate
   *     its state and switch to the question screen.
   * 4b. On failure: catch the thrown error, build a readable message, and store
   *     it in `error` state so it renders below the button. The loading flag is
   *     cleared so the button comes back and the player can try again.
   */
  async function handleStart() {
    setLoading(true);  // show "Summoning Franky…" and hide button
    setError(null);    // clear any error from a previous failed attempt

    try {
      const sessionResponse = await api.createSession();
      // createSession() resolved — hand the full response to App.
      // App's handleStart() will update all session state and switch screens.
      onStart(sessionResponse);
    } catch (err) {
      // Something went wrong (network issue, server error, rate limit, etc.).
      // Build a helpful message from whatever the server sent back, or fall
      // back to a generic message if the error body is empty or unparseable.
      const serverMessage =
        (typeof err === 'object' && err !== null && err.error)
          ? `Server error: ${err.error}`
          : 'Could not start the game. Check your connection and try again.';

      setError(serverMessage);

      // Restore the button so the player can try again without refreshing.
      setLoading(false);
    }
    // Note: we intentionally do NOT setLoading(false) in the success branch.
    // If onStart() succeeds, App unmounts this component and switches screens,
    // so clearing loading state here would be a no-op — or could cause a
    // React "can't update unmounted component" warning.
  }

  return (
    <div style={STYLES.container}>
      {/* ---- Title ---- */}
      <h1 style={STYLES.title}>🎃 FrankySense 🎃</h1>
      <p style={STYLES.subtitle}>
        A Python quiz where every wrong answer stitches Franky together…
      </p>

      {/*
        ---- Start button / Loading indicator ----
        While loading is false the button is shown. While loading is true the
        button disappears and "Summoning Franky…" takes its place. This prevents
        the player from clicking Start a second time while a request is in-flight.
      */}
      {loading ? (
        <p style={STYLES.loading}>Summoning Franky… 🧟</p>
      ) : (
        <button
          style={STYLES.button}
          onClick={handleStart}
          // Disable the button while loading as a safety net; the button is
          // hidden during loading anyway, but this guards against race conditions.
          disabled={loading}
          onMouseOver={(e) => {
            e.currentTarget.style.transform = 'scale(1.06)';
            e.currentTarget.style.boxShadow = '0 0 30px rgba(255, 117, 24, 0.75)';
          }}
          onMouseOut={(e) => {
            e.currentTarget.style.transform = 'scale(1)';
            e.currentTarget.style.boxShadow = '0 0 20px rgba(255, 117, 24, 0.5)';
          }}
        >
          Start Game 🎃
        </button>
      )}

      {/*
        ---- Error message ----
        Only rendered when `error` is non-null — i.e. when createSession() threw.
        Displayed after the button (or below the loading text) so it doesn't
        shift the layout unexpectedly.
      */}
      {error && (
        <div style={STYLES.error} role="alert">
          ⚠️ {error}
        </div>
      )}
    </div>
  );
}
