
import { useEffect, useState } from 'react'
import './StudentDashboard.css'
import StudentQuizzes from './StudentQuizzes'
import StudentAssignments from './StudentAssignments'
import { API_URL } from '../api'

function StudentDashboard({ user, onLogout }) {
  const firstLetter = user?.full_name?.charAt(0).toUpperCase() || 'S'

  // ENROLLED COURSES
  const [courses, setCourses] = useState([])
  const [loadingCourses, setLoadingCourses] = useState(true)
  const [courseError, setCourseError] = useState('')

  // EXPLORE COURSES
  const [availableCourses, setAvailableCourses] = useState([])
  const [loadingExplore, setLoadingExplore] = useState(true)
  const [exploreError, setExploreError] = useState('')
  const [enrollingCourseId, setEnrollingCourseId] = useState(null)
  const [enrollmentMessage, setEnrollmentMessage] = useState('')
  const [enrollmentError, setEnrollmentError] = useState('')

  // LEARNING PROGRESS
  const [progress, setProgress] = useState([])
  const [completedLessons, setCompletedLessons] = useState([])
  const [loadingProgress, setLoadingProgress] = useState(true)
  const [progressError, setProgressError] = useState('')

  // LESSON VIEWER
  const [selectedCourse, setSelectedCourse] = useState(null)
  const [courseLessons, setCourseLessons] = useState([])
  const [loadingLessons, setLoadingLessons] = useState(false)
  const [lessonError, setLessonError] = useState('')
  const [completingLessonId, setCompletingLessonId] = useState(null)
  const [lessonMessage, setLessonMessage] = useState('')
  const [completionError, setCompletionError] = useState('')

  // PDF VIEWER
  const [openingPdfId, setOpeningPdfId] = useState(null)
  const [pdfError, setPdfError] = useState('')

  const getToken = () => sessionStorage.getItem('access_token')

  const getErrorMessage = (data, fallback) => {
    if (Array.isArray(data?.detail)) {
      return data.detail.map((item) => item.msg).join(', ')
    }

    return data?.detail || fallback
  }

  // FETCH ENROLLED COURSES
  const fetchEnrolledCourses = async (token) => {
    const response = await fetch(`${API_URL}/enrollments/my-courses`, {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    })

    const data = await response.json()

    if (!response.ok) {
      throw new Error(
        getErrorMessage(data, 'Unable to load your courses.')
      )
    }

    const enrolledCourses = Array.isArray(data) ? data : []
    setCourses(enrolledCourses)

    return enrolledCourses
  }

  // FETCH PUBLISHED COURSES
  const fetchAvailableCourses = async (token) => {
    setLoadingExplore(true)
    setExploreError('')

    try {
      const response = await fetch(`${API_URL}/courses/`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          getErrorMessage(data, 'Unable to load available courses.')
        )
      }

      setAvailableCourses(Array.isArray(data) ? data : [])
    } catch (error) {
      console.error('Explore courses error:', error)
      setExploreError(error.message)
    } finally {
      setLoadingExplore(false)
    }
  }

  // FETCH LEARNING PROGRESS
  const fetchLearningProgress = async (token, enrolledCourses) => {
    setLoadingProgress(true)
    setProgressError('')

    try {
      const headers = {
        Authorization: `Bearer ${token}`,
      }

      const progressResponse = await fetch(
        `${API_URL}/progress/my-progress`,
        { headers }
      )

      const progressData = await progressResponse.json()

      if (!progressResponse.ok) {
        throw new Error(
          getErrorMessage(
            progressData,
            'Unable to load completed lessons.'
          )
        )
      }

      setCompletedLessons(
        Array.isArray(progressData) ? progressData : []
      )

      const courseProgress = await Promise.all(
        enrolledCourses.map(async (enrollment) => {
          if (!enrollment.course?.id) {
            return null
          }

          const courseId = enrollment.course.id

          const response = await fetch(
            `${API_URL}/progress/course/${courseId}`,
            { headers }
          )

          const data = await response.json()

          if (!response.ok) {
            throw new Error(
              getErrorMessage(
                data,
                `Unable to load progress for ${enrollment.course.title}.`
              )
            )
          }

          return {
            ...data,
            course_title: enrollment.course.title,
          }
        })
      )

      setProgress(courseProgress.filter(Boolean))
    } catch (error) {
      console.error('Progress error:', error)
      setProgressError(error.message)
    } finally {
      setLoadingProgress(false)
    }
  }

  // INITIAL DASHBOARD DATA
  useEffect(() => {
    const fetchDashboardData = async () => {
      const token = getToken()

      if (!token) {
        setCourseError('Your session has expired. Please log in again.')
        setProgressError('Your session has expired. Please log in again.')
        setExploreError('Your session has expired. Please log in again.')

        setLoadingCourses(false)
        setLoadingProgress(false)
        setLoadingExplore(false)
        return
      }

      fetchAvailableCourses(token)

      try {
        const enrolledCourses = await fetchEnrolledCourses(token)
        await fetchLearningProgress(token, enrolledCourses)
      } catch (error) {
        console.error('Dashboard courses error:', error)
        setCourseError(error.message)
        setLoadingProgress(false)
      } finally {
        setLoadingCourses(false)
      }
    }

    fetchDashboardData()
  }, [])

  // ENROLL IN A COURSE
  const handleEnrollCourse = async (courseId) => {
    const token = getToken()

    if (!token) {
      setEnrollmentError('Your session has expired. Please log in again.')
      return
    }

    setEnrollingCourseId(courseId)
    setEnrollmentMessage('')
    setEnrollmentError('')

    try {
      const response = await fetch(`${API_URL}/enrollments/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          course_id: courseId,
        }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          getErrorMessage(data, 'Unable to enroll in this course.')
        )
      }

      const enrolledCourses = await fetchEnrolledCourses(token)
      await fetchLearningProgress(token, enrolledCourses)

      setEnrollmentMessage(
        'You have successfully enrolled in the course!'
      )
    } catch (error) {
      console.error('Enrollment error:', error)
      setEnrollmentError(error.message)
    } finally {
      setEnrollingCourseId(null)
    }
  }

  // CHECK WHETHER STUDENT IS ENROLLED
  const isCourseEnrolled = (courseId) => {
    return courses.some(
      (enrollment) => enrollment.course?.id === courseId
    )
  }

  // FETCH LESSONS FOR A SELECTED COURSE
  const handleViewLessons = async (course) => {
    const token = getToken()

    if (!token) {
      setLessonError('Your session has expired. Please log in again.')
      return
    }

    setSelectedCourse(course)
    setCourseLessons([])
    setLessonError('')
    setLessonMessage('')
    setCompletionError('')
    setPdfError('')
    setLoadingLessons(true)

    try {
      const response = await fetch(
        `${API_URL}/courses/${course.id}/lessons`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          getErrorMessage(data, 'Unable to load course lessons.')
        )
      }

      setCourseLessons(Array.isArray(data) ? data : [])
    } catch (error) {
      console.error('Course lessons error:', error)
      setLessonError(error.message)
    } finally {
      setLoadingLessons(false)
    }
  }

  // VIEW LESSON PDF
  const handleViewPdf = async (lesson) => {
    const token = getToken()

    if (!token) {
      setPdfError('Your session has expired. Please log in again.')
      return
    }

    if (!lesson.pdf_url) {
      setPdfError('No PDF is available for this lesson.')
      return
    }

    setOpeningPdfId(lesson.id)
    setPdfError('')

    // Open a new tab immediately to avoid popup blocking.
    const pdfTab = window.open('', '_blank')

    if (!pdfTab) {
      setPdfError('Please allow pop-ups in your browser to view PDFs.')
      setOpeningPdfId(null)
      return
    }

    try {
      const pdfUrl = lesson.pdf_url.startsWith('http')
        ? lesson.pdf_url
        : `${API_URL}${lesson.pdf_url.startsWith('/') ? '' : '/'}${lesson.pdf_url}`

      const response = await fetch(pdfUrl, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      })

      if (!response.ok) {
        let errorMessage = 'Unable to open the PDF.'

        try {
          const data = await response.json()
          errorMessage = getErrorMessage(data, errorMessage)
        } catch {
          // Use the default error message.
        }

        throw new Error(errorMessage)
      }

      const pdfBlob = await response.blob()

      if (
        pdfBlob.type &&
        pdfBlob.type !== 'application/pdf' &&
        pdfBlob.type !== 'application/octet-stream'
      ) {
        throw new Error('The server did not return a valid PDF file.')
      }

      const pdfObjectUrl = URL.createObjectURL(pdfBlob)

      pdfTab.location.href = pdfObjectUrl

      // Keep the object URL available while the PDF tab is open.
      pdfTab.addEventListener('pagehide', () => {
        URL.revokeObjectURL(pdfObjectUrl)
      }, { once: true })
    } catch (error) {
      console.error('PDF viewing error:', error)

      pdfTab.close()
      setPdfError(error.message)
    } finally {
      setOpeningPdfId(null)
    }
  }

  // CHECK WHETHER A LESSON IS COMPLETED
  const isLessonCompleted = (lessonId) => {
    return completedLessons.some(
      (item) =>
        item.lesson_id === lessonId && item.is_completed === true
    )
  }

  // MARK LESSON AS COMPLETED
  const handleMarkCompleted = async (lessonId) => {
    const token = getToken()

    if (!token) {
      setCompletionError('Your session has expired. Please log in again.')
      return
    }

    setCompletingLessonId(lessonId)
    setLessonMessage('')
    setCompletionError('')

    try {
      const response = await fetch(
        `${API_URL}/progress/${lessonId}/complete`,
        {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          getErrorMessage(data, 'Unable to complete this lesson.')
        )
      }

      setLessonMessage('Lesson marked as completed successfully!')

      // Refresh progress after completing the lesson.
      const enrolledCourses = await fetchEnrolledCourses(token)
      await fetchLearningProgress(token, enrolledCourses)
    } catch (error) {
      console.error('Lesson completion error:', error)
      setCompletionError(error.message)
    } finally {
      setCompletingLessonId(null)
    }
  }

  // RETURN TO ENROLLED COURSES
  const handleBackToCourses = () => {
    setSelectedCourse(null)
    setCourseLessons([])
    setLessonError('')
    setLessonMessage('')
    setCompletionError('')
    setPdfError('')
  }

  return (
    <div className="dashboard-layout">
      {/* SIDEBAR */}
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-logo">L</div>
          <span>LearnSphere</span>
        </div>

        <div className="sidebar-label">MAIN MENU</div>

        <nav className="sidebar-nav">
          <a href="#dashboard" className="nav-link active">
            <span>â–¦</span> Dashboard
          </a>

          <a href="#my-courses-section" className="nav-link">
            <span>â–¤</span> My Courses
          </a>

          <a href="#explore-courses-section" className="nav-link">
            <span>âŒ•</span> Explore Courses
          </a>

          <a href="#progress-section" className="nav-link">
            <span>â—·</span> My Progress
          </a>

          <a href="#quizzes-section" className="nav-link">
            <span>â–£</span> Quizzes
          </a>

          <a href="#assignments-section" className="nav-link">
            <span>ðŸ“‹</span> Assignments
          </a>
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-user">
            <div className="avatar">{firstLetter}</div>

            <div>
              <strong>{user?.full_name}</strong>
              <small>Student Account</small>
            </div>
          </div>

          <button className="logout-button" onClick={onLogout}>
            â†ª <span>Logout</span>
          </button>
        </div>
      </aside>

      {/* MAIN DASHBOARD */}
      <main className="main-area" id="dashboard">
        {/* TOPBAR */}
        <header className="topbar">
          <div>
            <span className="eyebrow">LEARNING PLATFORM</span>
            <h2>Student Dashboard</h2>
          </div>

          <div className="topbar-profile">
            <div className="avatar">{firstLetter}</div>

            <div>
              <strong>{user?.full_name}</strong>
              <small>Student Account</small>
            </div>
          </div>
        </header>

        <div className="dashboard-body">
          {/* WELCOME BANNER */}
          <section className="welcome-banner">
            <div>
              <span className="banner-label">YOUR LEARNING SPACE</span>
              <h1>Welcome back, {user?.full_name}! ðŸ‘‹</h1>
              <p>
                Continue your learning journey and achieve your goals.
              </p>
            </div>

            <div className="banner-decoration">âœ¦</div>
          </section>

          {/* OVERVIEW */}
          <div className="section-intro">
            <h2>Your Learning Overview</h2>
            <p>Here is your learning space at a glance.</p>
          </div>

          <section className="dashboard-cards">
            <a href="#my-courses-section" className="dashboard-card">
              <div className="card-top">
                <div className="card-icon purple">â–¤</div>
                <span className="card-arrow">â†—</span>
              </div>
              <h3>My Courses</h3>
              <p>You are enrolled in {courses.length} course(s).</p>
              <span className="card-action">View my courses â†’</span>
            </a>

            <a href="#explore-courses-section" className="dashboard-card">
              <div className="card-top">
                <div className="card-icon orange">âŒ•</div>
                <span className="card-arrow">â†—</span>
              </div>
              <h3>Explore Courses</h3>
              <p>Discover published courses and start learning.</p>
              <span className="card-action">Browse courses â†’</span>
            </a>

            <a href="#progress-section" className="dashboard-card">
              <div className="card-top">
                <div className="card-icon green">â—·</div>
                <span className="card-arrow">â†—</span>
              </div>
              <h3>My Progress</h3>
              <p>Keep track of your learning activities.</p>
              <span className="card-action">View progress â†’</span>
            </a>

            <a href="#quizzes-section" className="dashboard-card">
              <div className="card-top">
                <div className="card-icon orange">â–£</div>
                <span className="card-arrow">â†—</span>
              </div>
              <h3>Quizzes</h3>
              <p>Practice your knowledge and test your skills.</p>
              <span className="card-action">View quizzes â†’</span>
            </a>

            {/* ASSIGNMENTS DASHBOARD CARD */}
            <a href="#assignments-section" className="dashboard-card">
              <div className="card-top">
                <div className="card-icon purple">ðŸ“‹</div>
                <span className="card-arrow">â†—</span>
              </div>
              <h3>Assignments</h3>
              <p>View assignments, submit your work and check your results.</p>
              <span className="card-action">View assignments â†’</span>
            </a>
          </section>

          {/* EXPLORE COURSES */}
          <section id="explore-courses-section" style={{ marginTop: '38px' }}>
            <div className="section-intro">
              <h2>Explore Available Courses</h2>
              <p>
                Discover published courses and enroll in the ones
                you want to learn.
              </p>
            </div>

            {enrollmentMessage && (
              <div className="panel">
                <p style={{ color: '#15803d' }}>{enrollmentMessage}</p>
              </div>
            )}

            {enrollmentError && (
              <div className="panel">
                <p style={{ color: '#dc2626' }}>{enrollmentError}</p>
              </div>
            )}

            {loadingExplore && (
              <div className="panel">
                <p>Loading available courses...</p>
              </div>
            )}

            {exploreError && (
              <div className="panel">
                <p style={{ color: '#dc2626' }}>{exploreError}</p>
              </div>
            )}

            {!loadingExplore && !exploreError &&
              availableCourses.length === 0 && (
                <div className="panel">
                  <h3>No courses available</h3>
                  <p>
                    Published courses will appear here when instructors
                    make them available.
                  </p>
                </div>
              )}

            {!loadingExplore && !exploreError &&
              availableCourses.length > 0 && (
                <div style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))',
                  gap: '20px',
                }}>
                  {availableCourses.map((course) => {
                    const enrolled = isCourseEnrolled(course.id)

                    return (
                      <div className="panel" key={course.id}
                        style={{ padding: '24px', borderRadius: '16px' }}>
                        <div style={{
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center',
                        }}>
                          <div className="card-icon purple">â–¤</div>
                          <span style={{
                            fontSize: '12px',
                            fontWeight: '600',
                            color: '#15803d',
                            background: '#dcfce7',
                            padding: '6px 10px',
                            borderRadius: '20px',
                          }}>
                            Published
                          </span>
                        </div>

                        <h3 style={{ marginTop: '18px' }}>{course.title}</h3>

                        <p style={{
                          color: '#64748b',
                          lineHeight: '1.6',
                          minHeight: '50px',
                        }}>
                          {course.description || 'No description available.'}
                        </p>

                        <div style={{
                          borderTop: '1px solid #e2e8f0',
                          marginTop: '18px',
                          paddingTop: '15px',
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center',
                          gap: '12px',
                        }}>
                          <strong>â‚¹{course.price ?? 0}</strong>

                          {enrolled ? (
                            <span style={{ color: '#15803d', fontWeight: '600' }}>
                              âœ“ Enrolled
                            </span>
                          ) : (
                            <button
                              className="instructor-create-btn"
                              onClick={() => handleEnrollCourse(course.id)}
                              disabled={enrollingCourseId !== null}
                            >
                              {enrollingCourseId === course.id
                                ? 'Enrolling...'
                                : 'Enroll Now'}
                            </button>
                          )}
                        </div>
                      </div>
                    )
                  })}
                </div>
              )}
          </section>

          {/* MY ENROLLED COURSES AND LESSON VIEWER */}
          <section id="my-courses-section" style={{ marginTop: '38px' }}>
            {!selectedCourse ? (
              <>
                <div className="section-intro">
                  <h2>My Enrolled Courses</h2>
                  <p>Continue learning from the courses you joined.</p>
                </div>

                {loadingCourses && (
                  <div className="panel">
                    <p>Loading your courses...</p>
                  </div>
                )}

                {courseError && (
                  <div className="panel">
                    <p style={{ color: '#dc2626' }}>{courseError}</p>
                  </div>
                )}

                {!loadingCourses && !courseError && courses.length === 0 && (
                  <div className="panel">
                    <h3>No courses yet</h3>
                    <p>
                      You have not enrolled in any courses yet.
                      Explore available courses to get started.
                    </p>
                  </div>
                )}

                {!loadingCourses && !courseError && courses.length > 0 && (
                  <div style={{
                    display: 'grid',
                    gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))',
                    gap: '20px',
                  }}>
                    {courses.map((enrollment) => (
                      <div key={enrollment.id} className="panel"
                        style={{ padding: '24px', borderRadius: '16px' }}>
                        <div style={{
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center',
                          marginBottom: '18px',
                        }}>
                          <div className="card-icon purple">â–¤</div>
                          <span style={{
                            fontSize: '12px',
                            fontWeight: '600',
                            color: enrollment.course?.is_published
                              ? '#15803d' : '#b45309',
                            background: enrollment.course?.is_published
                              ? '#dcfce7' : '#fef3c7',
                            padding: '6px 10px',
                            borderRadius: '20px',
                          }}>
                            {enrollment.course?.is_published
                              ? 'Published' : 'Unpublished'}
                          </span>
                        </div>

                        <h3 style={{ marginBottom: '10px' }}>
                          {enrollment.course?.title || 'Untitled Course'}
                        </h3>

                        <p style={{
                          color: '#64748b',
                          lineHeight: '1.6',
                          minHeight: '50px',
                        }}>
                          {enrollment.course?.description ||
                            'No description available.'}
                        </p>

                        <div style={{
                          borderTop: '1px solid #e2e8f0',
                          marginTop: '18px',
                          paddingTop: '15px',
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center',
                          gap: '10px',
                        }}>
                          <strong>â‚¹{enrollment.course?.price ?? 0}</strong>
                          <span style={{
                            color: '#15803d',
                            fontSize: '13px',
                            fontWeight: '600',
                          }}>
                            âœ“ Enrolled
                          </span>
                        </div>

                        <button
                          className="instructor-create-btn"
                          style={{ marginTop: '18px', width: '100%' }}
                          onClick={() => handleViewLessons(enrollment.course)}
                        >
                          View Lessons â†’
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </>
            ) : (
              <div className="panel" style={{ padding: '24px', borderRadius: '16px' }}>
                <button
                  className="instructor-create-btn"
                  onClick={handleBackToCourses}
                  style={{ marginBottom: '22px' }}
                >
                  â† Back to My Courses
                </button>

                <div className="section-intro">
                  <h2>{selectedCourse.title}</h2>
                  <p>Course lessons and learning materials.</p>
                </div>

                {lessonMessage && (
                  <p style={{ color: '#15803d', marginBottom: '15px' }}>
                    {lessonMessage}
                  </p>
                )}

                {completionError && (
                  <p style={{ color: '#dc2626', marginBottom: '15px' }}>
                    {completionError}
                  </p>
                )}

                {pdfError && (
                  <p style={{ color: '#dc2626', marginBottom: '15px' }}>
                    {pdfError}
                  </p>
                )}

                {loadingLessons && <p>Loading course lessons...</p>}

                {lessonError && (
                  <p style={{ color: '#dc2626' }}>{lessonError}</p>
                )}

                {!loadingLessons && !lessonError &&
                  courseLessons.length === 0 && (
                    <div>
                      <h3>No lessons available yet</h3>
                      <p>The instructor has not added lessons to this course.</p>
                    </div>
                  )}

                {!loadingLessons && courseLessons.length > 0 && (
                  <div style={{
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '18px',
                  }}>
                    {courseLessons.map((lesson, index) => {
                      const completed = isLessonCompleted(lesson.id)

                      return (
                        <div key={lesson.id} style={{
                          border: '1px solid #e2e8f0',
                          borderRadius: '12px',
                          padding: '20px',
                        }}>
                          <div style={{
                            display: 'flex',
                            justifyContent: 'space-between',
                            alignItems: 'center',
                            gap: '12px',
                            flexWrap: 'wrap',
                          }}>
                            <div>
                              <span style={{
                                color: '#64748b',
                                fontSize: '13px',
                              }}>
                                Lesson {lesson.order ?? index + 1}
                              </span>
                              <h3 style={{ marginTop: '6px' }}>
                                {lesson.title}
                              </h3>
                            </div>

                            <span style={{
                              color: completed ? '#15803d' : '#b45309',
                              background: completed ? '#dcfce7' : '#fef3c7',
                              padding: '6px 10px',
                              borderRadius: '20px',
                              fontSize: '12px',
                              fontWeight: '600',
                            }}>
                              {completed ? 'âœ“ Completed' : 'Not completed'}
                            </span>
                          </div>

                          <div style={{
                            marginTop: '16px',
                            color: '#475569',
                            lineHeight: '1.8',
                            whiteSpace: 'pre-wrap',
                          }}>
                            {lesson.content || 'No lesson content available.'}
                          </div>

                          {lesson.video_url && (
                            <div style={{ marginTop: '16px' }}>
                              <a
                                href={lesson.video_url}
                                target="_blank"
                                rel="noreferrer"
                                style={{
                                  color: '#2563eb',
                                  fontWeight: '600',
                                }}
                              >
                                â–¶ Watch lesson video
                              </a>
                            </div>
                          )}

                          {/* PDF LEARNING MATERIAL */}
                          {lesson.pdf_url && (
                            <div style={{
                              marginTop: '16px',
                              display: 'flex',
                              alignItems: 'center',
                              gap: '12px',
                              flexWrap: 'wrap',
                            }}>
                              <button
                                className="instructor-create-btn"
                                onClick={() => handleViewPdf(lesson)}
                                disabled={openingPdfId !== null}
                              >
                                {openingPdfId === lesson.id
                                  ? 'Opening PDF...'
                                  : 'ðŸ“„ View Lesson PDF'}
                              </button>

                              {lesson.pdf_filename && (
                                <span style={{
                                  color: '#64748b',
                                  fontSize: '13px',
                                }}>
                                  {lesson.pdf_filename}
                                </span>
                              )}
                            </div>
                          )}

                          <div style={{
                            marginTop: '18px',
                            borderTop: '1px solid #e2e8f0',
                            paddingTop: '16px',
                          }}>
                            {completed ? (
                              <span style={{
                                color: '#15803d',
                                fontWeight: '600',
                              }}>
                                âœ“ You have completed this lesson
                              </span>
                            ) : (
                              <button
                                className="instructor-create-btn"
                                onClick={() => handleMarkCompleted(lesson.id)}
                                disabled={completingLessonId !== null}
                              >
                                {completingLessonId === lesson.id
                                  ? 'Saving...'
                                  : 'Mark as Completed'}
                              </button>
                            )}
                          </div>
                        </div>
                      )
                    })}
                  </div>
                )}
              </div>
            )}
          </section>

          {/* LEARNING PROGRESS */}
          <section id="progress-section" style={{ marginTop: '38px' }}>
            <div className="section-intro">
              <h2>My Learning Progress</h2>
              <p>Track your completed lessons and course achievements.</p>
            </div>

            <div className="dashboard-cards" style={{ marginBottom: '24px' }}>
              <div className="dashboard-card">
                <div className="card-icon green">âœ“</div>
                <h3>Completed Lessons</h3>
                <p>{completedLessons.length} lessons completed</p>
              </div>

              <div className="dashboard-card">
                <div className="card-icon purple">â–¤</div>
                <h3>Enrolled Courses</h3>
                <p>{progress.length} courses tracked</p>
              </div>
            </div>

            {loadingProgress && (
              <div className="panel">
                <p>Loading your learning progress...</p>
              </div>
            )}

            {progressError && !loadingProgress && (
              <div className="panel">
                <p style={{ color: '#dc2626' }}>{progressError}</p>
              </div>
            )}

            {!loadingProgress && !progressError && progress.length === 0 && (
              <div className="panel">
                <h3>No progress available yet</h3>
                <p>Complete lessons to start tracking your progress.</p>
              </div>
            )}

            {!loadingProgress && !progressError && progress.length > 0 && (
              <div style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))',
                gap: '20px',
              }}>
                {progress.map((item) => {
                  const percentage = Math.min(
                    100,
                    Math.max(0, Number(item.completion_percentage) || 0)
                  )

                  return (
                    <div className="panel" key={item.course_id}
                      style={{ padding: '24px', borderRadius: '16px' }}>
                      <h3>{item.course_title}</h3>

                      <p style={{ color: '#64748b', marginTop: '12px' }}>
                        {item.completed_lessons} of {item.total_lessons}
                        {' '}lessons completed
                      </p>

                      <div style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        marginTop: '20px',
                        marginBottom: '10px',
                      }}>
                        <strong>Course Progress</strong>
                        <strong>{percentage}%</strong>
                      </div>

                      <div style={{
                        height: '10px',
                        background: '#e2e8f0',
                        borderRadius: '20px',
                        overflow: 'hidden',
                      }}>
                        <div style={{
                          height: '100%',
                          width: `${percentage}%`,
                          background: '#16a34a',
                          borderRadius: '20px',
                          transition: 'width 0.5s ease',
                        }} />
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </section>

          {/* QUIZZES */}
          <section id="quizzes-section" style={{ marginTop: '38px' }}>
            <StudentQuizzes user={user} />
          </section>

          {/* ASSIGNMENTS */}
          <StudentAssignments courses={courses} />

          {/* BOTTOM SECTION */}
          <section className="bottom-grid" style={{ marginTop: '38px' }}>
            <div className="panel getting-started">
              <div className="panel-heading">
                <div>
                  <h3>Getting Started</h3>
                  <p>Make the most of your learning experience.</p>
                </div>
                <span className="sparkle">âœ§</span>
              </div>

              <div className="step-item">
                <div className="step-number">01</div>
                <div>
                  <strong>Explore your courses</strong>
                  <p>Discover and enroll in available courses.</p>
                </div>
              </div>

              <div className="step-item">
                <div className="step-number">02</div>
                <div>
                  <strong>Learn at your own pace</strong>
                  <p>Work through lessons and learning materials.</p>
                </div>
              </div>

              <div className="step-item">
                <div className="step-number">03</div>
                <div>
                  <strong>Test your knowledge</strong>
                  <p>Complete quizzes and review your results.</p>
                </div>
              </div>
            </div>

            {/* PROFILE */}
            <div className="panel profile-panel">
              <div className="panel-heading">
                <div>
                  <h3>My Profile</h3>
                  <p>Your account information.</p>
                </div>
                <span className="status-badge">Active</span>
              </div>

              <div className="profile-details">
                <div className="profile-avatar">{firstLetter}</div>
                <h3>{user?.full_name}</h3>
                <p className="profile-role">Student Account</p>

                <div className="profile-info">
                  <div>
                    <span>Email address</span>
                    <strong>{user?.email}</strong>
                  </div>

                  <div>
                    <span>Account role</span>
                    <strong>{user?.role}</strong>
                  </div>
                </div>
              </div>
            </div>
          </section>

          {/* FOOTER */}
          <footer className="dashboard-footer">
            Â© 2026 LearnSphere LMS. All rights reserved.
          </footer>
        </div>
      </main>
    </div>
  )
}

export default StudentDashboard

