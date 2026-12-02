// Base URL for all backend requests.
// In production, Flask serves the React build from the same origin, so an
// empty string makes every fetch() call use a relative path (e.g. /sessions).
// In development, set VITE_API_BASE_URL=http://localhost:5000 in .env.local so
// that the Vite dev server can proxy requests to the Flask dev server.
const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";

/**
 * Error re-throw pattern:
 * When the server returns a non-2xx status it still sends a JSON body that
 * describes what went wrong (e.g. { "error": "rate limit exceeded" }).
 * We parse that body and throw it as the error so callers can inspect the
 * server's message rather than a generic "fetch failed" string.
 */

/**
 * Creates a new game session.
 *
 * POST /sessions
 *
 * @returns {Promise<SessionResponse>} The session object returned by the backend,
 *   including session_id, the first question, franky_stage, counts, and missed_topics.
 * @throws {Object} The parsed JSON error body if the response status is not OK.
 */
export async function createSession() {
  const response = await fetch(`${BASE_URL}/sessions`, {
    method: "POST",
  });

  if (!response.ok) {
    // Parse the error body so the caller gets the server's error message,
    // not just an HTTP status code.
    const errorBody = await response.json();
    throw errorBody;
  }

  return response.json();
}

/**
 * Submits an answer for the current question in a session.
 *
 * POST /sessions/:sessionId/answers
 *
 * @param {string} sessionId      - The UUID of the active session.
 * @param {number} questionIndex  - Zero-based index of the question being answered.
 * @param {number} selectedOption - Zero-based index of the chosen answer option.
 * @returns {Promise<AnswerResponse>} The result object returned by the backend,
 *   including result, feedback, franky_stage, counts, missed_topics, and next_question.
 * @throws {Object} The parsed JSON error body if the response status is not OK.
 */
export async function submitAnswer(sessionId, questionIndex, selectedOption) {
  const response = await fetch(`${BASE_URL}/sessions/${sessionId}/answers`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      question_index: questionIndex,
      selected_option: selectedOption,
    }),
  });

  if (!response.ok) {
    // Parse the error body so the caller gets the server's error message,
    // not just an HTTP status code.
    const errorBody = await response.json();
    throw errorBody;
  }

  return response.json();
}
