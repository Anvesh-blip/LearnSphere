
import { useCallback, useEffect, useState } from "react";
import "./StudentQuizzes.css";
import { API_URL } from '../api';

function StudentQuizzes({ user }) {
  const [quizzes, setQuizzes] = useState([]);
  const [selectedQuiz, setSelectedQuiz] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [review, setReview] = useState(null);

  // Quiz history states
  const [attempts, setAttempts] = useState([]);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [historyError, setHistoryError] = useState("");
  const [loadingReview, setLoadingReview] = useState(false);

  // Loading and error states
  const [loading, setLoading] = useState(true);
  const [loadingQuestions, setLoadingQuestions] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const token = sessionStorage.getItem("access_token");

  // API request helper
  const apiRequest = useCallback(async (url, options = {}) => {
    const response = await fetch(`${API_URL}${url}`, {
      ...options,
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        ...options.headers,
      },
    });

    if (!response.ok) {
      const data = await response.json().catch(() => ({}));

      throw new Error(
        data.detail || `Request failed with status ${response.status}`
      );
    }

    return response.json();
  }, [token]);

  // Load published quizzes
  useEffect(() => {
    const controller = new AbortController();

    async function loadQuizzes() {
      try {
        const data = await apiRequest("/quizzes/", {
          signal: controller.signal,
        });

        if (!controller.signal.aborted) {
          setQuizzes(data.filter((quiz) => quiz.is_published));
        }
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(err.message);
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    loadQuizzes();

    return () => controller.abort();
  }, [apiRequest]);

  // Load previous quiz attempts
  const loadQuizHistory = useCallback(async () => {
    if (!user?.id) {
      setAttempts([]);
      setHistoryError("Student information not available.");
      setLoadingHistory(false);
      return;
    }

    try {
      setLoadingHistory(true);
      setHistoryError("");

      const data = await apiRequest(
        `/quizzes/attempts/student/${user.id}`
      );

      setAttempts(data);
    } catch (err) {
      setHistoryError(err.message);
    } finally {
      setLoadingHistory(false);
    }
  }, [apiRequest, user]);

  // Load quiz history when the student changes
  useEffect(() => {
    const timer = setTimeout(() => {
      loadQuizHistory();
    }, 0);

    return () => clearTimeout(timer);
  }, [loadQuizHistory]);

  // Open a new quiz
  async function openQuiz(quiz) {
    try {
      setSelectedQuiz(quiz);
      setQuestions([]);
      setAnswers({});
      setReview(null);
      setError("");
      setLoadingQuestions(true);

      const data = await apiRequest(
        `/quizzes/${quiz.id}/questions`
      );

      setQuestions(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingQuestions(false);
    }
  }

  // Select an answer
  function selectAnswer(questionId, answer) {
    setAnswers((previous) => ({
      ...previous,
      [questionId]: answer,
    }));
  }

  // Submit quiz
  async function submitQuiz() {
    if (!user?.id) {
      setError("Unable to identify the logged-in student.");
      return;
    }

    if (Object.keys(answers).length !== questions.length) {
      setError("Please answer every question before submitting.");
      return;
    }

    try {
      setSubmitting(true);
      setError("");

      const payload = {
        answers: questions.map((question) => ({
          question_id: question.id,
          selected_answer: answers[question.id],
        })),
      };

      const result = await apiRequest(
        `/quizzes/${selectedQuiz.id}/submit/${user.id}`,
        {
          method: "POST",
          body: JSON.stringify(payload),
        }
      );

      const reviewData = await apiRequest(
        `/quizzes/attempts/${result.id}/review`
      );

      setReview(reviewData);

      // Refresh history after successful submission
      await loadQuizHistory();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  // Open a previous quiz attempt
  async function openAttemptReview(attempt) {
    try {
      setLoadingReview(true);
      setError("");

      const reviewData = await apiRequest(
        `/quizzes/attempts/${attempt.id}/review`
      );

      const matchingQuiz = quizzes.find(
        (quiz) => quiz.id === attempt.quiz_id
      );

      const quizForReview = matchingQuiz || {
        id: attempt.quiz_id,
        title: `Quiz #${attempt.quiz_id}`,
        description: "",
        course_id: null,
      };

      setSelectedQuiz(quizForReview);
      setQuestions([]);
      setAnswers({});
      setReview(reviewData);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingReview(false);
    }
  }

  // Return to quiz list
  function backToQuizzes() {
    setSelectedQuiz(null);
    setQuestions([]);
    setAnswers({});
    setReview(null);
    setError("");
  }

  if (loading) {
    return (
      <div className="quiz-panel">
        <p>Loading quizzes...</p>
      </div>
    );
  }

  return (
    <div className="student-quizzes">

      {/* Heading */}
      <div className="quiz-heading">
        <div>
          <span className="quiz-eyebrow">ASSESSMENTS</span>
          <h2>Knowledge Check</h2>
          <p>Challenge yourself and track your learning.</p>
        </div>

        <div className="quiz-count">
          <strong>{quizzes.length}</strong>
          <span>Available quizzes</span>
        </div>
      </div>

      {error && (
        <div className="quiz-error">
          {error}
        </div>
      )}

      {/* Quiz List */}
      {!selectedQuiz && (
        <>
          <div className="quiz-grid">
            {quizzes.length === 0 ? (
              <div className="quiz-empty">
                <h3>No quizzes available</h3>
                <p>
                  Published quizzes will appear here when your
                  instructor adds them.
                </p>
              </div>
            ) : (
              quizzes.map((quiz) => (
                <div className="quiz-card" key={quiz.id}>
                  <div className="quiz-card-icon">âœ¦</div>

                  <span className="quiz-status">Published</span>

                  <h3>{quiz.title}</h3>

                  <p>
                    {quiz.description ||
                      "Test your knowledge with this quiz."}
                  </p>

                  <div className="quiz-card-footer">
                    <span>Course #{quiz.course_id}</span>

                    <button onClick={() => openQuiz(quiz)}>
                      Start quiz â†’
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>

          {/* Quiz History */}
          <section className="quiz-history">
            <div className="quiz-history-heading">
              <div>
                <span className="quiz-eyebrow">YOUR PERFORMANCE</span>
                <h2>Quiz History</h2>
                <p>Review your previous quiz attempts and scores.</p>
              </div>

              <div className="quiz-count">
                <strong>{attempts.length}</strong>
                <span>Total attempts</span>
              </div>
            </div>

            {loadingHistory ? (
              <div className="quiz-empty">
                <p>Loading your quiz history...</p>
              </div>
            ) : historyError ? (
              <div className="quiz-error">
                {historyError}
              </div>
            ) : attempts.length === 0 ? (
              <div className="quiz-empty">
                <h3>No quiz attempts yet</h3>
                <p>
                  Complete your first quiz to see your results here.
                </p>
              </div>
            ) : (
              <div className="quiz-history-list">
                {attempts.map((attempt) => {
                  const matchingQuiz = quizzes.find(
                    (quiz) => quiz.id === attempt.quiz_id
                  );

                  const percentage =
                    attempt.total_questions > 0
                      ? Math.round(
                          (attempt.score / attempt.total_questions) * 100
                        )
                      : 0;

                  return (
                    <div
                      className="quiz-history-card"
                      key={attempt.id}
                    >
                      <div className="quiz-history-info">
                        <h3>
                          {matchingQuiz
                            ? matchingQuiz.title
                            : `Quiz #${attempt.quiz_id}`}
                        </h3>

                        <p>
                          Attempt ID: #{attempt.id}
                        </p>

                        <span>
                          Course ID:{" "}
                          {matchingQuiz?.course_id ?? "Unavailable"}
                        </span>
                      </div>

                      <div className="quiz-history-score">
                        <strong>
                          {attempt.score} / {attempt.total_questions}
                        </strong>
                        <span>{percentage}% score</span>
                      </div>

                      <button
                        className="quiz-history-button"
                        onClick={() => openAttemptReview(attempt)}
                        disabled={loadingReview}
                      >
                        Review answers â†’
                      </button>
                    </div>
                  );
                })}
              </div>
            )}
          </section>
        </>
      )}

      {/* Quiz Attempt */}
      {selectedQuiz && (
        <div className="quiz-attempt-panel">

          <button
            className="quiz-back-button"
            onClick={backToQuizzes}
          >
            â† Back to quizzes
          </button>

          {!review && (
            <>
              <div className="quiz-attempt-heading">
                <span>
                  {selectedQuiz.course_id
                    ? `COURSE #${selectedQuiz.course_id}`
                    : "PREVIOUS ATTEMPT"}
                </span>

                <h3>{selectedQuiz.title}</h3>

                <p>
                  {selectedQuiz.description ||
                    "Choose one answer for each question."}
                </p>
              </div>

              {loadingQuestions ? (
                <p>Loading questions...</p>
              ) : (
                <>
                  <div className="quiz-progress-info">
                    <span>
                      Answered {Object.keys(answers).length} of{" "}
                      {questions.length}
                    </span>
                  </div>

                  {questions.map((question, index) => (
                    <div
                      className="quiz-question-card"
                      key={question.id}
                    >
                      <h4>Question {index + 1}</h4>

                      <p>{question.question_text}</p>

                      <div className="quiz-options">
                        {["A", "B", "C", "D"].map((option) => {
                          const optionText =
                            question[`option_${option.toLowerCase()}`];

                          return (
                            <label
                              key={option}
                              className={`quiz-option ${
                                answers[question.id] === option
                                  ? "selected"
                                  : ""
                              }`}
                            >
                              <input
                                type="radio"
                                name={`question-${question.id}`}
                                value={option}
                                checked={
                                  answers[question.id] === option
                                }
                                onChange={() =>
                                  selectAnswer(question.id, option)
                                }
                              />

                              <span className="quiz-option-letter">
                                {option}
                              </span>

                              <span>{optionText}</span>
                            </label>
                          );
                        })}
                      </div>
                    </div>
                  ))}

                  {questions.length > 0 && (
                    <button
                      className="quiz-submit-button"
                      onClick={submitQuiz}
                      disabled={submitting}
                    >
                      {submitting ? "Submitting..." : "Submit quiz"}
                    </button>
                  )}

                  {questions.length === 0 && !loadingQuestions && (
                    <p>
                      No questions have been added to this quiz yet.
                    </p>
                  )}
                </>
              )}
            </>
          )}

          {/* Previous Attempt Loading */}
          {loadingReview && (
            <p>Loading your previous result...</p>
          )}

          {/* Quiz Result and Answer Review */}
          {review && (
            <div className="quiz-result">
              <div className="quiz-result-icon">âœ“</div>

              <span className="quiz-eyebrow">QUIZ COMPLETED</span>

              <h3>Your results</h3>

              <div className="quiz-score">
                {review.score} / {review.total_questions}
              </div>

              <p>
                You answered {review.score} out of{" "}
                {review.total_questions} questions correctly.
              </p>

              <h4>Answer review</h4>

              {review.answers.map((answer, index) => (
                <div
                  className={`quiz-review-card ${
                    answer.is_correct ? "correct" : "incorrect"
                  }`}
                  key={answer.question_id}
                >
                  <h5>
                    Question {index + 1}: {answer.question_text}
                  </h5>

                  <p>
                    Your answer:{" "}
                    <strong>{answer.selected_answer}</strong>
                  </p>

                  <p>
                    Correct answer:{" "}
                    <strong>{answer.correct_answer}</strong>
                  </p>

                  <span>
                    {answer.is_correct
                      ? "Correct answer"
                      : "Incorrect answer"}
                  </span>
                </div>
              ))}

              <button
                className="quiz-submit-button"
                onClick={backToQuizzes}
              >
                Back to quizzes
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default StudentQuizzes;

