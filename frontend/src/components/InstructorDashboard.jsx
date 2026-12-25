
import { useState, useEffect, useCallback } from 'react'
import './InstructorDashboard.css'
import { API_URL } from '../api'

function InstructorDashboard({ user, onLogout }) {
  // GENERAL DASHBOARD STATE
  const [activeSection, setActiveSection] = useState('Overview')
  const [stats, setStats] = useState(null)
  const [courses, setCourses] = useState([])
  const [quizzes, setQuizzes] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')

  // ASSIGNMENT MANAGEMENT STATE
  const [assignmentCourseId, setAssignmentCourseId] = useState('')
  const [assignments, setAssignments] = useState([])
  const [selectedAssignmentId, setSelectedAssignmentId] = useState('')
  const [assignmentSubmissions, setAssignmentSubmissions] = useState([])
  const [assignmentLoading, setAssignmentLoading] = useState(false)
  const [submissionsLoading, setSubmissionsLoading] = useState(false)
  const [assignmentError, setAssignmentError] = useState('')
  const [assignmentSuccess, setAssignmentSuccess] = useState('')
  const [reviewingSubmissionId, setReviewingSubmissionId] = useState(null)
  const [activeReviewSubmissionId, setActiveReviewSubmissionId] = useState(null)
  const [reviewForm, setReviewForm] = useState({
    marks_obtained: '',
    feedback: '',
  })

  // COURSE MANAGEMENT STATE
  const [showCourseModal, setShowCourseModal] = useState(false)
  const [saving, setSaving] = useState(false)
  const [formError, setFormError] = useState('')
  const [selectedCourse, setSelectedCourse] = useState(null)
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    price: '0',
  })

  // LESSON MANAGEMENT STATE
  const [lessons, setLessons] = useState([])
  const [selectedLesson, setSelectedLesson] = useState(null)
  const [selectedLessonCourse, setSelectedLessonCourse] = useState('')
  const [showLessonModal, setShowLessonModal] = useState(false)
  const [lessonSaving, setLessonSaving] = useState(false)
  const [lessonLoading, setLessonLoading] = useState(false)
  const [lessonError, setLessonError] = useState('')
  const [lessonForm, setLessonForm] = useState({
    title: '',
    content: '',
    video_url: '',
    order: '1',
  })

  // QUIZ MANAGEMENT STATE
  const [quizLoading, setQuizLoading] = useState(false)
  const [quizError, setQuizError] = useState('')
  const [showQuizModal, setShowQuizModal] = useState(false)
  const [quizSaving, setQuizSaving] = useState(false)
  const [quizFormError, setQuizFormError] = useState('')
  const [publishingQuizId, setPublishingQuizId] = useState(null)
  const [quizForm, setQuizForm] = useState({
    title: '',
    description: '',
    course_id: '',
  })

  // QUESTION MANAGEMENT STATE
  const [showQuestionModal, setShowQuestionModal] = useState(false)
  const [selectedQuestionQuiz, setSelectedQuestionQuiz] = useState(null)
  const [questionSaving, setQuestionSaving] = useState(false)
  const [questionError, setQuestionError] = useState('')
  const [questionForm, setQuestionForm] = useState({
    question_text: '',
    option_a: '',
    option_b: '',
    option_c: '',
    option_d: '',
    correct_answer: 'A',
  })

  // STUDENTS MANAGEMENT STATE
  const [students, setStudents] = useState([])
  const [studentLoading, setStudentLoading] = useState(false)
  const [studentError, setStudentError] = useState('')

  // PERFORMANCE ANALYTICS STATE
  const [performance, setPerformance] = useState(null)
  const [performanceLoading, setPerformanceLoading] = useState(false)
  const [performanceError, setPerformanceError] = useState('')

  // SIDEBAR MENU
  const menuItems = [
    { name: 'Overview', icon: 'â–¦' },
    { name: 'My Courses', icon: 'â–¤' },
    { name: 'Lessons', icon: 'â–£' },
    { name: 'Quizzes', icon: 'âœŽ' },
    { name: 'Assignments', icon: 'ðŸ“‹' },
    { name: 'Students', icon: 'â™™' },
    { name: 'Performance', icon: 'â–¥' },
  ]

  const firstName = user?.full_name?.split(' ')[0] || 'Instructor'
  const initial = user?.full_name?.charAt(0)?.toUpperCase() || 'I'

  const getToken = () => sessionStorage.getItem('access_token')

  // COMMON ERROR MESSAGE HANDLER
  const getErrorMessage = (data, fallback) => {
    if (Array.isArray(data?.detail)) {
      return data.detail.map((item) => item.msg).join(', ')
    }

    return data?.detail || fallback
  }

  // FETCH DASHBOARD DATA
  const fetchDashboardData = useCallback(async () => {
    setLoading(true)
    setError('')

    const token = getToken()

    if (!token) {
      setError('Your session has expired. Please sign in again.')
      setLoading(false)
      return
    }

    try {
      const headers = {
        Authorization: `Bearer ${token}`,
      }

      const [statsResponse, coursesResponse, quizzesResponse] =
        await Promise.all([
          fetch(`${API_URL}/courses/instructor/dashboard`, { headers }),
          fetch(`${API_URL}/courses/instructor/my-courses`, { headers }),
          fetch(`${API_URL}/quizzes/instructor/my-quizzes`, { headers }),
        ])

      if (
        !statsResponse.ok ||
        !coursesResponse.ok ||
        !quizzesResponse.ok
      ) {
        throw new Error('Unable to load instructor dashboard.')
      }

      const [statsData, coursesData, quizzesData] = await Promise.all([
        statsResponse.json(),
        coursesResponse.json(),
        quizzesResponse.json(),
      ])

      setStats(statsData)
      setCourses(coursesData)
      setQuizzes(quizzesData)

      if (coursesData.length > 0) {
        setAssignmentCourseId((previous) =>
          previous || String(coursesData[0].id)
        )
      } else {
        setAssignmentCourseId('')
        setAssignments([])
        setSelectedAssignmentId('')
        setAssignmentSubmissions([])
      }
    } catch (err) {
      console.error('Dashboard error:', err)
      setError(err.message || 'Something went wrong.')
    } finally {
      setLoading(false)
    }
  }, [])

  // FETCH ASSIGNMENTS FOR SELECTED COURSE
  const fetchAssignments = useCallback(async () => {
    if (!assignmentCourseId) {
      setAssignments([])
      setSelectedAssignmentId('')
      setAssignmentSubmissions([])
      return
    }

    const token = getToken()

    if (!token) {
      setAssignmentError('Your session has expired. Please sign in again.')
      return
    }

    setAssignmentLoading(true)
    setAssignmentError('')
    setAssignmentSuccess('')

    try {
      const response = await fetch(
        `${API_URL}/courses/${assignmentCourseId}/assignments`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          getErrorMessage(data, 'Unable to load assignments.')
        )
      }

      setAssignments(data)
      setSelectedAssignmentId('')
      setAssignmentSubmissions([])
    } catch (err) {
      console.error('Assignment loading error:', err)
      setAssignmentError(err.message || 'Something went wrong.')
      setAssignments([])
    } finally {
      setAssignmentLoading(false)
    }
  }, [assignmentCourseId])

  // FETCH SUBMISSIONS FOR AN ASSIGNMENT
  const fetchAssignmentSubmissions = async (assignmentId) => {
    if (!assignmentId) {
      setAssignmentSubmissions([])
      return
    }

    const token = getToken()

    if (!token) {
      setAssignmentError('Your session has expired. Please sign in again.')
      return
    }

    setSubmissionsLoading(true)
    setAssignmentError('')

    try {
      const response = await fetch(
        `${API_URL}/courses/assignments/${assignmentId}/submissions`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          getErrorMessage(data, 'Unable to load submissions.')
        )
      }

      setAssignmentSubmissions(data)
    } catch (err) {
      console.error('Submission loading error:', err)
      setAssignmentError(err.message || 'Unable to load submissions.')
      setAssignmentSubmissions([])
    } finally {
      setSubmissionsLoading(false)
    }
  }

  // DOWNLOAD STUDENT SUBMISSION
  const handleDownloadSubmission = async (submission) => {
    setAssignmentError('')

    try {
      const token = getToken()

      if (!token) {
        throw new Error('Your session has expired. Please sign in again.')
      }

      const response = await fetch(
        `${API_URL}/courses/assignments/submissions/${submission.id}/download`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      )

      if (!response.ok) {
        let data = {}

        try {
          data = await response.json()
        } catch {
          // The server did not return a JSON error body.
        }

        throw new Error(
          getErrorMessage(data, 'Unable to download submission.')
        )
      }

      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')

      link.href = url
      link.download = submission.file_name || 'submission'
      document.body.appendChild(link)
      link.click()
      link.remove()

      window.URL.revokeObjectURL(url)
    } catch (err) {
      console.error('Download error:', err)
      setAssignmentError(err.message || 'Unable to download submission.')
    }
  }

  // LOAD EXISTING REVIEW VALUES INTO THE FORM
  const prepareReviewForm = (submission) => {
    if (activeReviewSubmissionId === submission.id) return

    setActiveReviewSubmissionId(submission.id)
    setReviewForm({
      marks_obtained: submission.marks_obtained ?? '',
      feedback: submission.feedback || '',
    })
  }

  // REVIEW STUDENT SUBMISSION
  const handleReviewSubmission = async (e, submission) => {
    e.preventDefault()

    const marks = Number(reviewForm.marks_obtained)

    if (
      reviewForm.marks_obtained === '' ||
      !Number.isFinite(marks) ||
      marks < 0
    ) {
      setAssignmentError('Please enter valid marks.')
      return
    }

    const selectedAssignment = assignments.find(
      (assignment) =>
        String(assignment.id) === String(selectedAssignmentId)
    )

    if (
      selectedAssignment &&
      marks > Number(selectedAssignment.max_marks)
    ) {
      setAssignmentError(
        `Marks cannot exceed ${selectedAssignment.max_marks}.`
      )
      return
    }

    const token = getToken()

    if (!token) {
      setAssignmentError('Your session has expired. Please sign in again.')
      return
    }

    setReviewingSubmissionId(submission.id)
    setAssignmentError('')
    setAssignmentSuccess('')

    try {
      const response = await fetch(
        `${API_URL}/courses/assignments/submissions/${submission.id}/review`,
        {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({
            marks_obtained: marks,
            feedback: reviewForm.feedback.trim() || null,
          }),
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          getErrorMessage(data, 'Unable to review submission.')
        )
      }

      setAssignmentSuccess('Submission reviewed successfully!')
      setActiveReviewSubmissionId(null)
      setReviewForm({
        marks_obtained: '',
        feedback: '',
      })

      await fetchAssignmentSubmissions(selectedAssignmentId)
    } catch (err) {
      console.error('Submission review error:', err)
      setAssignmentError(err.message || 'Unable to review submission.')
    } finally {
      setReviewingSubmissionId(null)
    }
  }

  // LOAD DASHBOARD ON COMPONENT MOUNT
  useEffect(() => {
    const timer = setTimeout(() => {
      void fetchDashboardData()
    }, 0)

    return () => clearTimeout(timer)
  }, [fetchDashboardData])

  // LOAD ASSIGNMENTS WHEN SELECTED COURSE CHANGES
  useEffect(() => {
    if (!assignmentCourseId) return undefined

    const timer = setTimeout(() => {
      void fetchAssignments()
    }, 0)

    return () => clearTimeout(timer)
  }, [assignmentCourseId, fetchAssignments])
  // CREATE COURSE
  const openCreateCourse = () => {
    setSelectedCourse(null)
    setFormData({
      title: '',
      description: '',
      price: '0',
    })
    setFormError('')
    setSuccessMessage('')
    setShowCourseModal(true)
  }

  // EDIT COURSE
  const handleEditCourse = (course) => {
    setSelectedCourse(course)
    setFormData({
      title: course.title,
      description: course.description,
      price: String(course.price),
    })
    setFormError('')
    setSuccessMessage('')
    setShowCourseModal(true)
  }

  // SAVE COURSE
  const handleSaveCourse = async (e) => {
    e.preventDefault()
    setSaving(true)
    setFormError('')
    setSuccessMessage('')

    try {
      const token = getToken()

      if (!token) {
        throw new Error('Your session has expired. Please sign in again.')
      }

      const isEditing = selectedCourse !== null
      const url = isEditing
        ? `${API_URL}/courses/${selectedCourse.id}`
        : `${API_URL}/courses/`

      const response = await fetch(url, {
        method: isEditing ? 'PUT' : 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          title: formData.title.trim(),
          description: formData.description.trim(),
          price: Number(formData.price),
        }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(getErrorMessage(data, 'Unable to save course.'))
      }

      setShowCourseModal(false)
      setSelectedCourse(null)
      setSuccessMessage(
        isEditing
          ? 'Course updated successfully!'
          : 'Course created successfully!'
      )

      await fetchDashboardData()
    } catch (err) {
      setFormError(err.message)
    } finally {
      setSaving(false)
    }
  }

  // DELETE COURSE
  const handleDeleteCourse = async (course) => {
    const confirmed = window.confirm(
      `Are you sure you want to delete "${course.title}"?`
    )

    if (!confirmed) return

    try {
      const token = getToken()

      if (!token) {
        throw new Error('Your session has expired. Please sign in again.')
      }

      const response = await fetch(`${API_URL}/courses/${course.id}`, {
        method: 'DELETE',
        headers: {
          Authorization: `Bearer ${token}`,
        },
      })

      if (!response.ok) {
        const data = await response.json()
        throw new Error(getErrorMessage(data, 'Unable to delete course.'))
      }

      setSuccessMessage('Course deleted successfully!')
      await fetchDashboardData()
    } catch (err) {
      setError(err.message)
    }
  }

  // FETCH LESSONS
  const fetchLessons = async (courseId) => {
    const token = getToken()

    if (!courseId) {
      setLessons([])
      return
    }

    setLessonLoading(true)
    setLessonError('')

    try {
      if (!token) {
        throw new Error('Your session has expired. Please sign in again.')
      }

      const response = await fetch(
        `${API_URL}/courses/${courseId}/lessons`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(getErrorMessage(data, 'Unable to fetch lessons.'))
      }

      setLessons(data)
    } catch (err) {
      console.error('Lesson fetch error:', err)
      setLessonError(err.message)
      setLessons([])
    } finally {
      setLessonLoading(false)
    }
  }

  // CREATE LESSON
  const openCreateLesson = () => {
    setSelectedLesson(null)
    setLessonForm({
      title: '',
      content: '',
      video_url: '',
      order: String(lessons.length + 1),
    })
    setLessonError('')
    setSuccessMessage('')
    setShowLessonModal(true)
  }

  // EDIT LESSON
  const handleEditLesson = (lesson) => {
    setSelectedLesson(lesson)
    setSelectedLessonCourse(String(lesson.course_id))
    setLessonForm({
      title: lesson.title,
      content: lesson.content || '',
      video_url: lesson.video_url || '',
      order: String(lesson.order),
    })
    setLessonError('')
    setSuccessMessage('')
    setShowLessonModal(true)
  }

  // SAVE LESSON
  const handleSaveLesson = async (e) => {
    e.preventDefault()
    setLessonSaving(true)
    setLessonError('')
    setSuccessMessage('')

    const isEditing = selectedLesson !== null

    try {
      const token = getToken()

      if (!token) {
        throw new Error('Your session has expired. Please sign in again.')
      }

      if (!isEditing && !selectedLessonCourse) {
        throw new Error('Please select a course first.')
      }

      const url = isEditing
        ? `${API_URL}/courses/lessons/${selectedLesson.id}`
        : `${API_URL}/courses/${selectedLessonCourse}/lessons`

      const response = await fetch(url, {
        method: isEditing ? 'PUT' : 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          title: lessonForm.title.trim(),
          content: lessonForm.content.trim() || null,
          video_url: lessonForm.video_url.trim() || null,
          order: Number(lessonForm.order),
        }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(getErrorMessage(data, 'Unable to save lesson.'))
      }

      const courseId = isEditing
        ? data.course_id
        : selectedLessonCourse

      setShowLessonModal(false)
      setSelectedLesson(null)
      setSuccessMessage(
        isEditing
          ? 'Lesson updated successfully!'
          : 'Lesson created successfully!'
      )

      await fetchLessons(courseId)
    } catch (err) {
      setLessonError(err.message)
    } finally {
      setLessonSaving(false)
    }
  }

  // DELETE LESSON
  const handleDeleteLesson = async (lesson) => {
    const confirmed = window.confirm(
      `Are you sure you want to delete "${lesson.title}"?`
    )

    if (!confirmed) return

    try {
      const token = getToken()

      if (!token) {
        throw new Error('Your session has expired. Please sign in again.')
      }

      const response = await fetch(
        `${API_URL}/courses/lessons/${lesson.id}`,
        {
          method: 'DELETE',
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      )

      if (!response.ok) {
        const data = await response.json()
        throw new Error(getErrorMessage(data, 'Unable to delete lesson.'))
      }

      setLessonError('')
      setSuccessMessage('Lesson deleted successfully!')
      await fetchLessons(lesson.course_id)
    } catch (err) {
      setLessonError(err.message)
    }
  }

  // FETCH INSTRUCTOR QUIZZES
  const fetchInstructorQuizzes = async () => {
    const token = getToken()
    setQuizLoading(true)
    setQuizError('')

    try {
      if (!token) {
        throw new Error('Your session has expired. Please sign in again.')
      }

      const response = await fetch(
        `${API_URL}/quizzes/instructor/my-quizzes`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(getErrorMessage(data, 'Unable to fetch quizzes.'))
      }

      setQuizzes(data)
    } catch (err) {
      console.error('Quiz fetch error:', err)
      setQuizError(err.message)
    } finally {
      setQuizLoading(false)
    }
  }

  // FETCH STUDENTS ENROLLED IN INSTRUCTOR'S COURSES
  const fetchInstructorStudents = async () => {
    const token = getToken()
    setStudentLoading(true)
    setStudentError('')

    try {
      if (!token) {
        throw new Error('Your session has expired. Please sign in again.')
      }

      const response = await fetch(
        `${API_URL}/enrollments/instructor/students`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          getErrorMessage(data, 'Unable to fetch students.')
        )
      }

      setStudents(data)
    } catch (err) {
      console.error('Student fetch error:', err)
      setStudentError(err.message)
      setStudents([])
    } finally {
      setStudentLoading(false)
    }
  }

  // FETCH INSTRUCTOR PERFORMANCE ANALYTICS
  const fetchInstructorPerformance = async () => {
    const token = getToken()
    setPerformanceLoading(true)
    setPerformanceError('')

    try {
      if (!token) {
        throw new Error('Your session has expired. Please sign in again.')
      }

      const response = await fetch(
        `${API_URL}/quizzes/instructor/performance`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          getErrorMessage(data, 'Unable to fetch performance analytics.')
        )
      }

      setPerformance(data)
    } catch (err) {
      console.error('Performance fetch error:', err)
      setPerformanceError(err.message)
      setPerformance(null)
    } finally {
      setPerformanceLoading(false)
    }
  }

  // CREATE QUIZ
  const openCreateQuiz = () => {
    setQuizForm({
      title: '',
      description: '',
      course_id: courses.length > 0 ? String(courses[0].id) : '',
    })
    setQuizFormError('')
    setSuccessMessage('')
    setShowQuizModal(true)
  }

  // SAVE QUIZ
  const handleSaveQuiz = async (e) => {
    e.preventDefault()
    setQuizSaving(true)
    setQuizFormError('')
    setSuccessMessage('')

    try {
      const token = getToken()

      if (!token) {
        throw new Error('Your session has expired. Please sign in again.')
      }

      if (!quizForm.course_id) {
        throw new Error('Please select a course.')
      }

      const response = await fetch(`${API_URL}/quizzes/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          title: quizForm.title.trim(),
          description: quizForm.description.trim() || null,
          course_id: Number(quizForm.course_id),
          is_published: false,
        }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(getErrorMessage(data, 'Unable to create quiz.'))
      }

      setShowQuizModal(false)
      setQuizForm({
        title: '',
        description: '',
        course_id: '',
      })

      setSuccessMessage('Quiz created successfully! It is currently a draft.')
      await fetchDashboardData()
    } catch (err) {
      setQuizFormError(err.message)
    } finally {
      setQuizSaving(false)
    }
  }

  // OPEN ADD QUESTION FORM
  const openAddQuestion = (quiz) => {
    if (quiz.is_published) {
      setQuizError(
        'Questions cannot be changed through this form after a quiz is published.'
      )
      return
    }

    setSelectedQuestionQuiz(quiz)
    setQuestionForm({
      question_text: '',
      option_a: '',
      option_b: '',
      option_c: '',
      option_d: '',
      correct_answer: 'A',
    })
    setQuestionError('')
    setSuccessMessage('')
    setShowQuestionModal(true)
  }

  // ADD QUESTION TO QUIZ
  const handleAddQuestion = async (e) => {
    e.preventDefault()
    setQuestionSaving(true)
    setQuestionError('')
    setSuccessMessage('')

    try {
      const token = getToken()

      if (!token) {
        throw new Error('Your session has expired. Please sign in again.')
      }

      if (!selectedQuestionQuiz) {
        throw new Error('Please select a quiz.')
      }

      const response = await fetch(
        `${API_URL}/quizzes/${selectedQuestionQuiz.id}/questions`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({
            question_text: questionForm.question_text.trim(),
            option_a: questionForm.option_a.trim(),
            option_b: questionForm.option_b.trim(),
            option_c: questionForm.option_c.trim(),
            option_d: questionForm.option_d.trim(),
            correct_answer: questionForm.correct_answer,
          }),
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(getErrorMessage(data, 'Unable to add question.'))
      }

      setSuccessMessage(
        `Question added successfully to "${selectedQuestionQuiz.title}"!`
      )

      setQuestionForm({
        question_text: '',
        option_a: '',
        option_b: '',
        option_c: '',
        option_d: '',
        correct_answer: 'A',
      })
    } catch (err) {
      setQuestionError(err.message)
    } finally {
      setQuestionSaving(false)
    }
  }

  // PUBLISH QUIZ
  const handlePublishQuiz = async (quiz) => {
    const confirmed = window.confirm(
      `Are you sure you want to publish "${quiz.title}"? Students will be able to access it.`
    )

    if (!confirmed) return

    setPublishingQuizId(quiz.id)
    setQuizError('')
    setSuccessMessage('')

    try {
      const token = getToken()

      if (!token) {
        throw new Error('Your session has expired. Please sign in again.')
      }

      const response = await fetch(
        `${API_URL}/quizzes/${quiz.id}/publish`,
        {
          method: 'PATCH',
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(getErrorMessage(data, 'Unable to publish quiz.'))
      }

      setSuccessMessage(`"${quiz.title}" published successfully!`)
      await fetchDashboardData()
    } catch (err) {
      setQuizError(err.message)
    } finally {
      setPublishingQuizId(null)
    }
  }

  // CHANGE ACTIVE SECTION
  const handleSectionChange = (section) => {
    setActiveSection(section)
    setSuccessMessage('')
    setLessonError('')
    setQuizError('')
    setStudentError('')
    setPerformanceError('')
    setAssignmentError('')
    setAssignmentSuccess('')

    if (section === 'Quizzes') {
      fetchInstructorQuizzes()
    }

    if (section === 'Students') {
      fetchInstructorStudents()
    }

    if (section === 'Performance') {
      fetchInstructorPerformance()
    }

    if (section === 'Assignments' && assignmentCourseId) {
      void fetchAssignments()
    }
  }

  return (
    <div className="instructor-layout">
      {/* SIDEBAR */}
      <aside className="instructor-sidebar">
        <div className="instructor-brand">
          <span className="instructor-brand-logo">L</span>
          <span>LearnSphere</span>
        </div>

        <p className="instructor-sidebar-label">INSTRUCTOR MENU</p>

        <nav className="instructor-nav">
          {menuItems.map((item) => (
            <button
              key={item.name}
              className={`instructor-nav-link ${
                activeSection === item.name ? 'active' : ''
              }`}
              onClick={() => handleSectionChange(item.name)}
            >
              <span>{item.icon}</span>
              {item.name}
            </button>
          ))}
        </nav>

        <div className="instructor-sidebar-bottom">
          <div className="instructor-sidebar-user">
            <div className="instructor-avatar">{initial}</div>
            <div>
              <strong>{user?.full_name}</strong>
              <small>Instructor</small>
            </div>
          </div>

          <button className="instructor-logout" onClick={onLogout}>
            â†ª Sign Out
          </button>
        </div>
      </aside>

      {/* MAIN CONTENT */}
      <main className="instructor-main">
        {/* TOP BAR */}
        <header className="instructor-topbar">
          <div>
            <span className="instructor-eyebrow">
              LEARNING MANAGEMENT SYSTEM
            </span>
            <h2>{activeSection}</h2>
          </div>

          <div className="instructor-top-profile">
            <div className="instructor-avatar">{initial}</div>
            <div>
              <strong>{user?.full_name}</strong>
              <small>Instructor Account</small>
            </div>
          </div>
        </header>

        <div className="instructor-content">
          {/* WELCOME BANNER */}
          <section className="instructor-welcome">
            <div>
              <span>INSTRUCTOR WORKSPACE</span>
              <h1>Welcome back, {firstName}!</h1>
              <p>
                Manage your courses and help students achieve their goals.
              </p>
            </div>
            <div className="instructor-welcome-icon">ðŸŽ“</div>
          </section>

          {/* SUCCESS MESSAGE */}
          {successMessage && (
            <div className="instructor-success-message">
              {successMessage}
            </div>
          )}

          {/* DASHBOARD LOADING */}
          {loading && (
            <p className="instructor-loading">
              Loading your dashboard...
            </p>
          )}

          {/* DASHBOARD ERROR */}
          {error && (
            <div className="instructor-error">
              {error}
              <button onClick={fetchDashboardData}>Retry</button>
            </div>
          )}

          {/* OVERVIEW */}
          {!loading && !error && activeSection === 'Overview' && stats && (
            <>
              <h2 className="instructor-section-title">Your Overview</h2>

              <div className="instructor-stats-grid">
                <div className="instructor-stat-card">
                  <span>Total Courses</span>
                  <h2>{stats.total_courses}</h2>
                </div>
                <div className="instructor-stat-card">
                  <span>Published Courses</span>
                  <h2>{stats.published_courses}</h2>
                </div>
                <div className="instructor-stat-card">
                  <span>Total Enrollments</span>
                  <h2>{stats.total_enrollments}</h2>
                </div>
                <div className="instructor-stat-card">
                  <span>Unique Students</span>
                  <h2>{stats.unique_students}</h2>
                </div>
                <div className="instructor-stat-card">
                  <span>Total Quizzes</span>
                  <h2>{stats.total_quizzes}</h2>
                </div>
                <div className="instructor-stat-card">
                  <span>Published Quizzes</span>
                  <h2>{stats.published_quizzes}</h2>
                </div>
              </div>

              <h2 className="instructor-section-title">Recent Courses</h2>

              <div className="instructor-courses-grid">
                {courses.slice(0, 3).map((course) => (
                  <div className="instructor-course-card" key={course.id}>
                    <h3>{course.title}</h3>
                    <p>{course.description}</p>
                    <span>
                      {course.is_published ? 'Published' : 'Draft'}
                    </span>
                  </div>
                ))}

                {courses.length === 0 && (
                  <p>You haven't created any courses yet.</p>
                )}
              </div>
            </>
          )}

          {/* MY COURSES */}
          {!loading && !error && activeSection === 'My Courses' && (
            <>
              <div className="instructor-course-header">
                <h2>Your Courses ({courses.length})</h2>
                <button
                  className="instructor-create-btn"
                  onClick={openCreateCourse}
                >
                  + Create Course
                </button>
              </div>

              <div className="instructor-courses-grid">
                {courses.map((course) => (
                  <div className="instructor-course-card" key={course.id}>
                    <h3>{course.title}</h3>
                    <p>{course.description}</p>
                    <p>Price: â‚¹{course.price}</p>
                    <span>
                      {course.is_published ? 'Published' : 'Draft'}
                    </span>

                    <div className="instructor-course-actions">
                      <button
                        className="instructor-edit-btn"
                        onClick={() => handleEditCourse(course)}
                      >
                        Edit
                      </button>
                      <button
                        className="instructor-delete-btn"
                        onClick={() => handleDeleteCourse(course)}
                      >
                        Delete
                      </button>
                    </div>
                  </div>
                ))}

                {courses.length === 0 && (
                  <div className="instructor-empty-state">
                    <h3>No courses yet</h3>
                    <p>Create your first course to get started.</p>
                  </div>
                )}
              </div>
            </>
          )}

          {/* LESSONS */}
          {!loading && !error && activeSection === 'Lessons' && (
            <section className="instructor-lessons">
              <div className="instructor-course-header">
                <h2>Manage Lessons</h2>
              </div>

              <div className="instructor-form-group instructor-lesson-course-select">
                <label htmlFor="lesson-course">Select Course</label>
                <select
                  id="lesson-course"
                  value={selectedLessonCourse}
                  onChange={(e) => {
                    const courseId = e.target.value
                    setSelectedLessonCourse(courseId)
                    setLessons([])
                    setLessonError('')
                    setSuccessMessage('')

                    if (courseId) void fetchLessons(courseId)
                  }}
                >
                  <option value="">Choose a course</option>
                  {courses.map((course) => (
                    <option key={course.id} value={course.id}>
                      {course.title}
                    </option>
                  ))}
                </select>
              </div>

              {selectedLessonCourse && (
                <button
                  className="instructor-create-btn instructor-lesson-create-btn"
                  onClick={openCreateLesson}
                >
                  + Create Lesson
                </button>
              )}

              {lessonError && (
                <div className="instructor-error">{lessonError}</div>
              )}

              {lessonLoading && (
                <p className="instructor-loading">Loading lessons...</p>
              )}

              {!selectedLessonCourse && (
                <div className="instructor-empty-state instructor-lesson-empty">
                  <h3>Select a course</h3>
                  <p>Choose a course to view and manage its lessons.</p>
                </div>
              )}

              {selectedLessonCourse &&
                !lessonLoading &&
                !lessonError &&
                lessons.length === 0 && (
                  <div className="instructor-empty-state instructor-lesson-empty">
                    <h3>No lessons found</h3>
                    <p>Create your first lesson for this course.</p>
                  </div>
                )}

              {!lessonLoading && lessons.length > 0 && (
                <div className="instructor-courses-grid instructor-lessons-grid">
                  {lessons.map((lesson) => (
                    <div className="instructor-course-card" key={lesson.id}>
                      <div className="instructor-lesson-card-heading">
                        <span className="instructor-lesson-number">
                          Lesson {lesson.order}
                        </span>
                      </div>

                      <h3>{lesson.title}</h3>
                      <p>{lesson.content || 'No description provided.'}</p>

                      {lesson.video_url && (
                        <a
                          href={lesson.video_url}
                          target="_blank"
                          rel="noreferrer"
                          className="instructor-lesson-video"
                        >
                          Watch Lesson Video
                        </a>
                      )}

                      <div className="instructor-course-actions">
                        <button
                          className="instructor-edit-btn"
                          onClick={() => handleEditLesson(lesson)}
                        >
                          Edit
                        </button>
                        <button
                          className="instructor-delete-btn"
                          onClick={() => handleDeleteLesson(lesson)}
                        >
                          Delete
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>
          )}

          {/* QUIZZES */}
          {!loading && !error && activeSection === 'Quizzes' && (
            <section className="instructor-quizzes">
              <div className="instructor-course-header">
                <h2>Your Quizzes ({quizzes.length})</h2>
                <button
                  className="instructor-create-btn"
                  onClick={openCreateQuiz}
                >
                  + Create Quiz
                </button>
              </div>

              {quizLoading && (
                <p className="instructor-loading">Loading your quizzes...</p>
              )}

              {quizError && (
                <div className="instructor-error">
                  {quizError}
                  <button onClick={fetchInstructorQuizzes}>Retry</button>
                </div>
              )}

              {!quizLoading && !quizError && (
                <div className="instructor-courses-grid">
                  {quizzes.map((quiz) => {
                    const course = courses.find(
                      (item) => item.id === quiz.course_id
                    )

                    return (
                      <div className="instructor-course-card" key={quiz.id}>
                        <h3>{quiz.title}</h3>
                        <p>
                          {quiz.description || 'No description provided.'}
                        </p>
                        <p>
                          Course: {course?.title || `Course #${quiz.course_id}`}
                        </p>

                        <span>
                          {quiz.is_published ? 'Published' : 'Draft'}
                        </span>

                        <div className="instructor-course-actions">
                          {!quiz.is_published ? (
                            <>
                              <button
                                className="instructor-create-btn"
                                onClick={() => openAddQuestion(quiz)}
                              >
                                + Add Questions
                              </button>

                              <button
                                className="instructor-save-btn"
                                onClick={() => handlePublishQuiz(quiz)}
                                disabled={publishingQuizId === quiz.id}
                              >
                                {publishingQuizId === quiz.id
                                  ? 'Publishing...'
                                  : 'Publish Quiz'}
                              </button>
                            </>
                          ) : (
                            <span className="instructor-published-label">
                              âœ“ Quiz Published
                            </span>
                          )}
                        </div>
                      </div>
                    )
                  })}

                  {quizzes.length === 0 && (
                    <div className="instructor-empty-state">
                      <h3>No quizzes yet</h3>
                      <p>
                        Create your first quiz to assess your students.
                      </p>
                    </div>
                  )}
                </div>
              )}
            </section>
          )}

          {/* ASSIGNMENTS */}
          {!loading && !error && activeSection === 'Assignments' && (
            <section className="instructor-assignments">
              <div className="instructor-course-header">
                <div>
                  <h2>Assignment Management</h2>
                  <p>
                    View assignments, download student submissions,
                    and provide marks and feedback.
                  </p>
                </div>

                <button
                  className="instructor-create-btn"
                  onClick={() => void fetchAssignments()}
                  disabled={assignmentLoading || !assignmentCourseId}
                >
                  {assignmentLoading ? 'Refreshing...' : 'Refresh'}
                </button>
              </div>

              <div className="instructor-form-group">
                <label htmlFor="assignment-course">Select Course</label>
                <select
                  id="assignment-course"
                  value={assignmentCourseId}
                  onChange={(e) => {
                    setAssignmentCourseId(e.target.value)
                    setAssignments([])
                    setSelectedAssignmentId('')
                    setAssignmentSubmissions([])
                    setAssignmentError('')
                    setAssignmentSuccess('')
                  }}
                >
                  <option value="">Choose a course</option>
                  {courses.map((course) => (
                    <option key={course.id} value={course.id}>
                      {course.title}
                    </option>
                  ))}
                </select>
              </div>

              {courses.length === 0 && (
                <div className="instructor-empty-state">
                  <h3>No courses available</h3>
                  <p>Create a course before managing assignments.</p>
                </div>
              )}

              {assignmentCourseId && (
                <div className="instructor-form-group">
                  <label htmlFor="assignment-select">
                    Select Assignment
                  </label>
                  <select
                    id="assignment-select"
                    value={selectedAssignmentId}
                    onChange={(e) => {
                      const assignmentId = e.target.value

                      setSelectedAssignmentId(assignmentId)
                      setAssignmentSubmissions([])
                      setAssignmentError('')
                      setAssignmentSuccess('')
                      setActiveReviewSubmissionId(null)

                      if (assignmentId) {
                        void fetchAssignmentSubmissions(assignmentId)
                      }
                    }}
                  >
                    <option value="">Choose an assignment</option>
                    {assignments.map((assignment) => (
                      <option key={assignment.id} value={assignment.id}>
                        {assignment.title}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              {assignmentLoading && (
                <p className="instructor-loading">
                  Loading assignments...
                </p>
              )}

              {assignmentError && (
                <div className="instructor-error">
                  {assignmentError}
                </div>
              )}

              {assignmentSuccess && (
                <div className="instructor-success-message">
                  {assignmentSuccess}
                </div>
              )}

              {!assignmentLoading &&
                assignmentCourseId &&
                !assignmentError &&
                assignments.length === 0 && (
                  <div className="instructor-empty-state">
                    <h3>No assignments found</h3>
                    <p>There are no assignments for this course yet.</p>
                  </div>
                )}

              {/* SELECTED ASSIGNMENT DETAILS */}
              {selectedAssignmentId &&
                assignments
                  .filter(
                    (assignment) =>
                      String(assignment.id) ===
                      String(selectedAssignmentId)
                  )
                  .map((assignment) => (
                    <div
                      className="instructor-course-card"
                      key={assignment.id}
                    >
                      <h3>{assignment.title}</h3>
                      <p>
                        {assignment.description ||
                          'No description provided.'}
                      </p>
                      <p>
                        <strong>Maximum Marks:</strong>{' '}
                        {assignment.max_marks}
                      </p>
                      <p>
                        <strong>Due Date:</strong>{' '}
                        {assignment.due_date
                          ? new Date(
                              assignment.due_date
                            ).toLocaleString()
                          : 'Not specified'}
                      </p>
                    </div>
                  ))}

              {/* STUDENT SUBMISSIONS */}
              {selectedAssignmentId && (
                <>
                  <div className="instructor-course-header">
                    <h2>
                      Student Submissions ({assignmentSubmissions.length})
                    </h2>
                    <button
                      className="instructor-create-btn"
                      onClick={() =>
                        void fetchAssignmentSubmissions(selectedAssignmentId)
                      }
                      disabled={submissionsLoading}
                    >
                      {submissionsLoading ? 'Refreshing...' : 'Refresh'}
                    </button>
                  </div>

                  {submissionsLoading && (
                    <p className="instructor-loading">
                      Loading student submissions...
                    </p>
                  )}

                  {!submissionsLoading &&
                    !assignmentError &&
                    assignmentSubmissions.length === 0 && (
                      <div className="instructor-empty-state">
                        <h3>No submissions yet</h3>
                        <p>
                          Student submissions will appear here when students
                          upload their work.
                        </p>
                      </div>
                    )}

                  {!submissionsLoading &&
                    assignmentSubmissions.length > 0 && (
                      <div className="instructor-courses-grid">
                        {assignmentSubmissions.map((submission) => (
                          <div
                            className="instructor-course-card"
                            key={submission.id}
                          >
                            <div className="instructor-lesson-card-heading">
                              <span className="instructor-lesson-number">
                                Submission #{submission.id}
                              </span>
                            </div>

                            <h3>
                              {submission.student_name ||
                                `Student #${submission.student_id}`}
                            </h3>

                            <p>
                              <strong>Email:</strong>{' '}
                              {submission.student_email || 'Not available'}
                            </p>

                            <p>
                              <strong>File:</strong>{' '}
                              {submission.file_name || 'Submission file'}
                            </p>

                            <p>
                              <strong>Submitted:</strong>{' '}
                              {submission.submitted_at
                                ? new Date(
                                    submission.submitted_at
                                  ).toLocaleString()
                                : 'Not available'}
                            </p>

                            <p>
                              <strong>Status:</strong>{' '}
                              {submission.reviewed_at
                                ? 'Reviewed'
                                : 'Pending Review'}
                            </p>

                            {submission.marks_obtained !== null &&
                              submission.marks_obtained !== undefined && (
                                <p>
                                  <strong>Marks:</strong>{' '}
                                  {submission.marks_obtained} /{' '}
                                  {
                                    assignments.find(
                                      (assignment) =>
                                        String(assignment.id) ===
                                        String(selectedAssignmentId)
                                    )?.max_marks
                                  }
                                </p>
                              )}

                            {submission.feedback && (
                              <p>
                                <strong>Feedback:</strong>{' '}
                                {submission.feedback}
                              </p>
                            )}

                            <button
                              type="button"
                              className="instructor-create-btn"
                              onClick={() =>
                                void handleDownloadSubmission(submission)
                              }
                            >
                              Download Submission
                            </button>

                            <form
                              className="instructor-course-form"
                              onSubmit={(e) =>
                                handleReviewSubmission(e, submission)
                              }
                            >
                              <h3>Review Submission</h3>

                              <div className="instructor-form-group">
                                <label htmlFor={`marks-${submission.id}`}>
                                  Marks Obtained
                                </label>
                                <input
                                  id={`marks-${submission.id}`}
                                  type="number"
                                  min="0"
                                  max={
                                    assignments.find(
                                      (assignment) =>
                                        String(assignment.id) ===
                                        String(selectedAssignmentId)
                                    )?.max_marks
                                  }
                                  step="0.01"
                                  required
                                  value={
                                    activeReviewSubmissionId === submission.id
                                      ? reviewForm.marks_obtained
                                      : submission.marks_obtained ?? ''
                                  }
                                  onFocus={() =>
                                    prepareReviewForm(submission)
                                  }
                                  onChange={(e) => {
                                    if (
                                      activeReviewSubmissionId !== submission.id
                                    ) {
                                      prepareReviewForm(submission)
                                    }

                                    setReviewForm((previous) => ({
                                      ...previous,
                                      marks_obtained: e.target.value,
                                    }))
                                  }}
                                />
                              </div>

                              <div className="instructor-form-group">
                                <label htmlFor={`feedback-${submission.id}`}>
                                  Feedback
                                </label>
                                <textarea
                                  id={`feedback-${submission.id}`}
                                  rows="3"
                                  placeholder="Enter feedback for the student"
                                  value={
                                    activeReviewSubmissionId === submission.id
                                      ? reviewForm.feedback
                                      : submission.feedback || ''
                                  }
                                  onFocus={() =>
                                    prepareReviewForm(submission)
                                  }
                                  onChange={(e) => {
                                    if (
                                      activeReviewSubmissionId !== submission.id
                                    ) {
                                      prepareReviewForm(submission)
                                    }

                                    setReviewForm((previous) => ({
                                      ...previous,
                                      feedback: e.target.value,
                                    }))
                                  }}
                                />
                              </div>

                              <button
                                type="submit"
                                className="instructor-save-btn"
                                disabled={reviewingSubmissionId !== null}
                              >
                                {reviewingSubmissionId === submission.id
                                  ? 'Saving Review...'
                                  : 'Save Review'}
                              </button>
                            </form>
                          </div>
                        ))}
                      </div>
                    )}
                </>
              )}
            </section>
          )}

          {/* STUDENTS SECTION */}
          {!loading && !error && activeSection === 'Students' && (
            <section className="instructor-students">
              <div className="instructor-course-header">
                <h2>Enrolled Students ({students.length})</h2>
                <button
                  className="instructor-create-btn"
                  onClick={fetchInstructorStudents}
                  disabled={studentLoading}
                >
                  {studentLoading ? 'Refreshing...' : 'Refresh'}
                </button>
              </div>

              {studentLoading && (
                <p className="instructor-loading">Loading students...</p>
              )}

              {studentError && (
                <div className="instructor-error">
                  {studentError}
                  <button onClick={fetchInstructorStudents}>Retry</button>
                </div>
              )}

              {!studentLoading && !studentError && students.length > 0 && (
                <div className="instructor-courses-grid">
                  {students.map((student) => (
                    <div
                      className="instructor-course-card"
                      key={student.enrollment_id}
                    >
                      <div className="instructor-lesson-card-heading">
                        <span className="instructor-lesson-number">
                          Student #{student.student_id}
                        </span>
                      </div>

                      <h3>{student.student_name}</h3>
                      <p>
                        <strong>Email:</strong> {student.student_email}
                      </p>
                      <p>
                        <strong>Course:</strong> {student.course_title}
                      </p>
                      <span>Enrollment #{student.enrollment_id}</span>
                    </div>
                  ))}
                </div>
              )}

              {!studentLoading &&
                !studentError &&
                students.length === 0 && (
                  <div className="instructor-empty-state">
                    <h3>No students enrolled yet</h3>
                    <p>
                      Students enrolled in your courses will appear here.
                    </p>
                  </div>
                )}
            </section>
          )}

          {/* PERFORMANCE ANALYTICS */}
          {!loading && !error && activeSection === 'Performance' && (
            <section className="instructor-performance">
              <div className="instructor-course-header">
                <div>
                  <h2>Performance Analytics</h2>
                  <p>
                    Track quiz results and monitor student performance.
                  </p>
                </div>

                <button
                  className="instructor-create-btn"
                  onClick={fetchInstructorPerformance}
                  disabled={performanceLoading}
                >
                  {performanceLoading
                    ? 'Refreshing...'
                    : 'Refresh Analytics'}
                </button>
              </div>

              {performanceLoading && (
                <p className="instructor-loading">
                  Loading performance analytics...
                </p>
              )}

              {performanceError && (
                <div className="instructor-error">
                  {performanceError}
                  <button onClick={fetchInstructorPerformance}>Retry</button>
                </div>
              )}

              {!performanceLoading &&
                !performanceError &&
                performance && (
                  <>
                    <h2 className="instructor-section-title">
                      Overall Performance
                    </h2>

                    <div className="instructor-stats-grid">
                      <div className="instructor-stat-card">
                        <span>Total Quiz Attempts</span>
                        <h2>{performance.total_attempts}</h2>
                      </div>
                      <div className="instructor-stat-card">
                        <span>Average Score</span>
                        <h2>{performance.average_score}%</h2>
                      </div>
                      <div className="instructor-stat-card">
                        <span>Highest Score</span>
                        <h2>{performance.highest_score}%</h2>
                      </div>
                      <div className="instructor-stat-card">
                        <span>Lowest Score</span>
                        <h2>{performance.lowest_score}%</h2>
                      </div>
                    </div>

                    <h2 className="instructor-section-title">
                      Quiz-wise Performance
                    </h2>

                    {performance.quiz_performance.length > 0 ? (
                      <div className="instructor-courses-grid">
                        {performance.quiz_performance.map((quiz) => (
                          <div
                            className="instructor-course-card"
                            key={quiz.quiz_id}
                          >
                            <h3>{quiz.quiz_title}</h3>
                            <p>
                              <strong>Course:</strong> {quiz.course_title}
                            </p>
                            <p>
                              <strong>Total Attempts:</strong>{' '}
                              {quiz.total_attempts}
                            </p>
                            <p>
                              <strong>Average Score:</strong>{' '}
                              {quiz.average_score}%
                            </p>
                            <p>
                              <strong>Highest Score:</strong>{' '}
                              {quiz.highest_score}%
                            </p>
                            <p>
                              <strong>Lowest Score:</strong>{' '}
                              {quiz.lowest_score}%
                            </p>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className="instructor-empty-state">
                        <h3>No quiz performance available</h3>
                        <p>Student quiz attempts will appear here.</p>
                      </div>
                    )}

                    <h2 className="instructor-section-title">
                      Student-wise Performance
                    </h2>

                    {performance.student_performance.length > 0 ? (
                      <div className="instructor-courses-grid">
                        {performance.student_performance.map((student) => (
                          <div
                            className="instructor-course-card"
                            key={student.student_id}
                          >
                            <div className="instructor-lesson-card-heading">
                              <span className="instructor-lesson-number">
                                Student #{student.student_id}
                              </span>
                            </div>
                            <h3>{student.student_name}</h3>
                            <p>
                              <strong>Total Attempts:</strong>{' '}
                              {student.total_attempts}
                            </p>
                            <p>
                              <strong>Average Score:</strong>{' '}
                              {student.average_score}%
                            </p>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className="instructor-empty-state">
                        <h3>No student performance available</h3>
                        <p>
                          Student results will appear after they submit quizzes.
                        </p>
                      </div>
                    )}
                  </>
                )}
            </section>
          )}

          {/* CREATE / EDIT COURSE MODAL */}
          {showCourseModal && (
            <div className="instructor-modal-overlay">
              <div className="instructor-modal">
                <div className="instructor-modal-header">
                  <h2>
                    {selectedCourse ? 'Edit Course' : 'Create New Course'}
                  </h2>
                  <button
                    className="instructor-modal-close"
                    onClick={() => setShowCourseModal(false)}
                    type="button"
                  >
                    Ã—
                  </button>
                </div>

                <form
                  className="instructor-course-form"
                  onSubmit={handleSaveCourse}
                >
                  <div className="instructor-form-group">
                    <label>Course Title</label>
                    <input
                      type="text"
                      placeholder="Enter course title"
                      minLength={3}
                      maxLength={200}
                      required
                      value={formData.title}
                      onChange={(e) =>
                        setFormData({ ...formData, title: e.target.value })
                      }
                    />
                  </div>

                  <div className="instructor-form-group">
                    <label>Course Description</label>
                    <textarea
                      placeholder="Describe what students will learn"
                      minLength={10}
                      required
                      value={formData.description}
                      onChange={(e) =>
                        setFormData({
                          ...formData,
                          description: e.target.value,
                        })
                      }
                    />
                  </div>

                  <div className="instructor-form-group">
                    <label>Course Price (â‚¹)</label>
                    <input
                      type="number"
                      min="0"
                      step="0.01"
                      required
                      value={formData.price}
                      onChange={(e) =>
                        setFormData({ ...formData, price: e.target.value })
                      }
                    />
                  </div>

                  {formError && (
                    <div className="instructor-form-error">{formError}</div>
                  )}

                  <div className="instructor-form-buttons">
                    <button
                      type="button"
                      className="instructor-cancel-btn"
                      onClick={() => setShowCourseModal(false)}
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      className="instructor-save-btn"
                      disabled={saving}
                    >
                      {saving
                        ? 'Saving...'
                        : selectedCourse
                          ? 'Update Course'
                          : 'Create Course'}
                    </button>
                  </div>
                </form>
              </div>
            </div>
          )}

          {/* CREATE / EDIT LESSON MODAL */}
          {showLessonModal && (
            <div className="instructor-modal-overlay">
              <div className="instructor-modal">
                <div className="instructor-modal-header">
                  <h2>
                    {selectedLesson ? 'Edit Lesson' : 'Create New Lesson'}
                  </h2>
                  <button
                    className="instructor-modal-close"
                    type="button"
                    onClick={() => setShowLessonModal(false)}
                  >
                    Ã—
                  </button>
                </div>

                <form
                  className="instructor-course-form"
                  onSubmit={handleSaveLesson}
                >
                  <div className="instructor-form-group">
                    <label>Lesson Title</label>
                    <input
                      type="text"
                      placeholder="Enter lesson title"
                      minLength={2}
                      maxLength={200}
                      required
                      value={lessonForm.title}
                      onChange={(e) =>
                        setLessonForm({
                          ...lessonForm,
                          title: e.target.value,
                        })
                      }
                    />
                  </div>

                  <div className="instructor-form-group">
                    <label>Lesson Content</label>
                    <textarea
                      placeholder="Enter lesson content"
                      value={lessonForm.content}
                      onChange={(e) =>
                        setLessonForm({
                          ...lessonForm,
                          content: e.target.value,
                        })
                      }
                    />
                  </div>

                  <div className="instructor-form-group">
                    <label>Video URL (Optional)</label>
                    <input
                      type="url"
                      placeholder="https://example.com/video"
                      value={lessonForm.video_url}
                      onChange={(e) =>
                        setLessonForm({
                          ...lessonForm,
                          video_url: e.target.value,
                        })
                      }
                    />
                  </div>

                  <div className="instructor-form-group">
                    <label>Lesson Order</label>
                    <input
                      type="number"
                      min="1"
                      step="1"
                      required
                      value={lessonForm.order}
                      onChange={(e) =>
                        setLessonForm({
                          ...lessonForm,
                          order: e.target.value,
                        })
                      }
                    />
                  </div>

                  {lessonError && (
                    <div className="instructor-form-error">{lessonError}</div>
                  )}

                  <div className="instructor-form-buttons">
                    <button
                      type="button"
                      className="instructor-cancel-btn"
                      onClick={() => setShowLessonModal(false)}
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      className="instructor-save-btn"
                      disabled={lessonSaving}
                    >
                      {lessonSaving
                        ? 'Saving...'
                        : selectedLesson
                          ? 'Update Lesson'
                          : 'Create Lesson'}
                    </button>
                  </div>
                </form>
              </div>
            </div>
          )}

          {/* CREATE QUIZ MODAL */}
          {showQuizModal && (
            <div className="instructor-modal-overlay">
              <div className="instructor-modal">
                <div className="instructor-modal-header">
                  <h2>Create New Quiz</h2>
                  <button
                    className="instructor-modal-close"
                    type="button"
                    onClick={() => setShowQuizModal(false)}
                    disabled={quizSaving}
                  >
                    Ã—
                  </button>
                </div>

                <form
                  className="instructor-course-form"
                  onSubmit={handleSaveQuiz}
                >
                  <div className="instructor-form-group">
                    <label htmlFor="quiz-title">Quiz Title</label>
                    <input
                      id="quiz-title"
                      type="text"
                      placeholder="Enter quiz title"
                      minLength={3}
                      maxLength={200}
                      required
                      value={quizForm.title}
                      onChange={(e) =>
                        setQuizForm({ ...quizForm, title: e.target.value })
                      }
                    />
                  </div>

                  <div className="instructor-form-group">
                    <label htmlFor="quiz-description">
                      Quiz Description
                    </label>
                    <textarea
                      id="quiz-description"
                      placeholder="Describe this quiz (optional)"
                      value={quizForm.description}
                      onChange={(e) =>
                        setQuizForm({
                          ...quizForm,
                          description: e.target.value,
                        })
                      }
                    />
                  </div>

                  <div className="instructor-form-group">
                    <label htmlFor="quiz-course">Select Course</label>
                    <select
                      id="quiz-course"
                      required
                      value={quizForm.course_id}
                      onChange={(e) =>
                        setQuizForm({
                          ...quizForm,
                          course_id: e.target.value,
                        })
                      }
                    >
                      <option value="">Choose a course</option>
                      {courses.map((course) => (
                        <option key={course.id} value={course.id}>
                          {course.title}
                        </option>
                      ))}
                    </select>
                  </div>

                  <p className="instructor-quiz-draft-note">
                    This quiz will be saved as a draft. Students cannot access
                    it until you publish it.
                  </p>

                  {quizFormError && (
                    <div className="instructor-form-error">
                      {quizFormError}
                    </div>
                  )}

                  <div className="instructor-form-buttons">
                    <button
                      type="button"
                      className="instructor-cancel-btn"
                      onClick={() => setShowQuizModal(false)}
                      disabled={quizSaving}
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      className="instructor-save-btn"
                      disabled={quizSaving || courses.length === 0}
                    >
                      {quizSaving ? 'Creating...' : 'Create Quiz'}
                    </button>
                  </div>
                </form>
              </div>
            </div>
          )}

          {/* ADD QUESTION MODAL */}
          {showQuestionModal && (
            <div className="instructor-modal-overlay">
              <div className="instructor-modal">
                <div className="instructor-modal-header">
                  <h2>Add Question</h2>
                  <button
                    className="instructor-modal-close"
                    type="button"
                    onClick={() => {
                      if (!questionSaving) {
                        setShowQuestionModal(false)
                        setSelectedQuestionQuiz(null)
                      }
                    }}
                    disabled={questionSaving}
                  >
                    Ã—
                  </button>
                </div>

                <form
                  className="instructor-course-form"
                  onSubmit={handleAddQuestion}
                >
                  <p>
                    Quiz: <strong>{selectedQuestionQuiz?.title}</strong>
                  </p>

                  <div className="instructor-form-group">
                    <label htmlFor="question-text">Question</label>
                    <textarea
                      id="question-text"
                      placeholder="Enter your question"
                      minLength={5}
                      required
                      value={questionForm.question_text}
                      onChange={(e) =>
                        setQuestionForm({
                          ...questionForm,
                          question_text: e.target.value,
                        })
                      }
                    />
                  </div>

                  {['a', 'b', 'c', 'd'].map((option) => (
                    <div className="instructor-form-group" key={option}>
                      <label htmlFor={`option-${option}`}>
                        Option {option.toUpperCase()}
                      </label>
                      <input
                        id={`option-${option}`}
                        type="text"
                        placeholder={`Enter option ${option.toUpperCase()}`}
                        required
                        value={questionForm[`option_${option}`]}
                        onChange={(e) =>
                          setQuestionForm({
                            ...questionForm,
                            [`option_${option}`]: e.target.value,
                          })
                        }
                      />
                    </div>
                  ))}

                  <div className="instructor-form-group">
                    <label htmlFor="correct-answer">Correct Answer</label>
                    <select
                      id="correct-answer"
                      required
                      value={questionForm.correct_answer}
                      onChange={(e) =>
                        setQuestionForm({
                          ...questionForm,
                          correct_answer: e.target.value,
                        })
                      }
                    >
                      <option value="A">Option A</option>
                      <option value="B">Option B</option>
                      <option value="C">Option C</option>
                      <option value="D">Option D</option>
                    </select>
                  </div>

                  {questionError && (
                    <div className="instructor-form-error">
                      {questionError}
                    </div>
                  )}

                  <div className="instructor-form-buttons">
                    <button
                      type="button"
                      className="instructor-cancel-btn"
                      onClick={() => {
                        if (!questionSaving) {
                          setShowQuestionModal(false)
                          setSelectedQuestionQuiz(null)
                        }
                      }}
                      disabled={questionSaving}
                    >
                      Close
                    </button>

                    <button
                      type="submit"
                      className="instructor-save-btn"
                      disabled={questionSaving}
                    >
                      {questionSaving ? 'Adding...' : 'Add Question'}
                    </button>
                  </div>
                </form>
              </div>
            </div>
          )}

          {/* FOOTER */}
          <footer className="instructor-footer">
            Â© 2026 LearnSphere LMS. All rights reserved.
          </footer>
        </div>
      </main>
    </div>
  )
}

export default InstructorDashboard

