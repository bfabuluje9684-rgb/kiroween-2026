import { useState } from 'react';
import StartScreen from './StartScreen';
import GameOverScreen from './GameOverScreen';
import VictoryScreen from './VictoryScreen';
import QuestionCard from './QuestionCard';
import StitchedMonster from './StitchedMonster';
import FeedbackPanel from './FeedbackPanel';
import ScoreDisplay from './ScoreDisplay';
import * as api from './api';

/**
 * App — top-level component and state container.
 *
 * All game state lives here so every screen can read and update it via props.
 * The `screen` value drives which screen is rendered; all other state is passed
 * down as props to the active screen component.
 */
export default function App() {
  // Full session response from createSession() — contains session_id and initial data.
  const [sessionData, setSessionData] = useState(null);

  // The current question object: { index, text, options, topic }.
  // correct_index is never present here — it stays on the backend.
  const [currentQuestion, setCurrentQuestion] = useState(null);

  // Franky's current stage (1–5). Stage 5 means game over.
  const [frankyStage, setFrankyStage] = useState(1);

  // Running totals of correct and wrong answers in this session.
  const [correctCount, setCorrectCount] = useState(0);
  const [wrongCount, setWrongCount] = useState(0);

  // Ordered list of topic keys for every wrong answer (e.g. ["loops", "functions"]).
  // Used by StitchedMonster and WeakSpotsSummary.
  const [missedTopics, setMissedTopics] = useState([]);

  // Backend session state: "active" | "win" | "game_over".
  // Stored here so FeedbackPanel's onNext can read it without another API call.
  const [sessionState, setSessionState] = useState('active');

  // Which screen is currently visible.
  // "start" ? "question" ? "game_over" or "victory" ? "start" (play again)
  const [screen, setScreen] = useState('start');

  // Latest answer response (result + feedback). Non-null while FeedbackPanel is shown.
  const [answerResult, setAnswerResult] = useState(null);

  // Next question from the answer response, shown after the player clicks Next.
  const [nextQuestion, setNextQuestion] = useState(null);

  // True while an answer request is in flight (prevents double submission).
  const [submitting, setSubmitting] = useState(false);

  // Message shown on the question screen (400/409) or the start screen (404).
  const [errorMessage, setErrorMessage] = useState(null);

  // -----------------------------------------------------------------------
  // handleStart — called by StartScreen once createSession() resolves.
  // Populates all state from the initial session response and shows the first
  // question.
  // -----------------------------------------------------------------------
  function handleStart(sessionResponse) {
    setSessionData(sessionResponse);
    setCurrentQuestion(sessionResponse.question);
    setFrankyStage(sessionResponse.franky_stage);
    setCorrectCount(sessionResponse.correct_count);
    setWrongCount(sessionResponse.wrong_count);
    setMissedTopics(sessionResponse.missed_topics);
    setSessionState('active');
    setAnswerResult(null);
    setNextQuestion(null);
    setSubmitting(false);
    setErrorMessage(null);
    setScreen('question');
  }

  // -----------------------------------------------------------------------
  // handleAnswer — submits the chosen option. Updates all state from the
  // response but does NOT change `screen`; FeedbackPanel is shown instead.
  // -----------------------------------------------------------------------
  async function handleAnswer(selectedOption) {
    if (submitting || answerResult || !sessionData || !currentQuestion) return;
    setSubmitting(true);
    setErrorMessage(null);

    try {
      const res = await api.submitAnswer(
        sessionData.session_id,
        currentQuestion.index,
        selectedOption,
      );
      setFrankyStage(res.franky_stage);
      setCorrectCount(res.correct_count);
      setWrongCount(res.wrong_count);
      setMissedTopics(res.missed_topics);
      setSessionState(res.session_state);
      setNextQuestion(res.next_question ?? null);
      setAnswerResult({ result: res.result, feedback: res.feedback });
    } catch (err) {
      if (err && typeof err === 'object' && err.error === 'session_not_found') {
        // 404: session expired. Return to the start screen with a message.
        setErrorMessage('Your session has expired. Please start a new game.');
        setSessionData(null);
        setCurrentQuestion(null);
        setAnswerResult(null);
        setNextQuestion(null);
        setScreen('start');
      } else {
        // 400/409 or network failure: stay on the current question.
        setErrorMessage('Something went wrong. Please try again.');
      }
    } finally {
      setSubmitting(false);
    }
  }

  // -----------------------------------------------------------------------
  // handleNext — FeedbackPanel's button. Uses the already-stored sessionState.
  // -----------------------------------------------------------------------
  function handleNext() {
    setAnswerResult(null);
    if (sessionState === 'game_over') {
      setScreen('game_over');
    } else if (sessionState === 'win') {
      setScreen('victory');
    } else if (nextQuestion) {
      setCurrentQuestion(nextQuestion);
      setNextQuestion(null);
    }
  }

  // -----------------------------------------------------------------------
  // handlePlayAgain — resets all state and creates a fresh session.
  // -----------------------------------------------------------------------
  async function handlePlayAgain() {
    setSessionData(null);
    setCurrentQuestion(null);
    setFrankyStage(1);
    setCorrectCount(0);
    setWrongCount(0);
    setMissedTopics([]);
    setSessionState('active');
    setAnswerResult(null);
    setNextQuestion(null);
    setSubmitting(false);
    setErrorMessage(null);
    try {
      handleStart(await api.createSession());
    } catch {
      setErrorMessage('Could not start a new game. Please try again.');
      setScreen('start');
    }
  }

  // -----------------------------------------------------------------------
  // Render the active screen.
  // -----------------------------------------------------------------------
  if (screen === 'start') {
    return (
      <>
        {errorMessage && (
          <div role="alert" style={ERROR_STYLE}>{errorMessage}</div>
        )}
        <StartScreen onStart={handleStart} />
      </>
    );
  }

  if (screen === 'question' && currentQuestion) {
    return (
      <div className="question-screen" style={{ padding: '1rem' }}>
        <ScoreDisplay correctCount={correctCount} wrongCount={wrongCount} />
        <StitchedMonster frankyStage={frankyStage} missedTopics={missedTopics} />
        <QuestionCard
          question={currentQuestion}
          onAnswer={handleAnswer}
          disabled={submitting || answerResult !== null}
        />
        {errorMessage && (
          <div role="alert" style={{ ...ERROR_STYLE, position: 'static', margin: '1rem auto' }}>
            {errorMessage}
          </div>
        )}
        {answerResult && (
          <FeedbackPanel
            result={answerResult.result}
            feedback={answerResult.feedback}
            frankyStage={frankyStage}
            sessionState={sessionState}
            onNext={handleNext}
          />
        )}
      </div>
    );
  }

  if (screen === 'game_over') {
    return (
      <GameOverScreen
        correctCount={correctCount}
        wrongCount={wrongCount}
        totalQuestions={correctCount + wrongCount}
        missedTopics={missedTopics}
        onPlayAgain={handlePlayAgain}
      />
    );
  }

  if (screen === 'victory') {
    return (
      <VictoryScreen
        correctCount={correctCount}
        wrongCount={wrongCount}
        missedTopics={missedTopics}
        onPlayAgain={handlePlayAgain}
      />
    );
  }

  return null;
}

const ERROR_STYLE = {
  position: 'fixed',
  top: '1rem',
  left: '50%',
  transform: 'translateX(-50%)',
  zIndex: 10,
  padding: '0.75rem 1.5rem',
  borderRadius: '0.5rem',
  background: 'rgba(220, 38, 38, 0.15)',
  border: '1px solid rgba(220, 38, 38, 0.6)',
  color: '#fca5a5',
  fontSize: '0.95rem',
  textAlign: 'center',
};