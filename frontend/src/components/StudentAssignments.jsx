
import { useEffect, useState } from 'react'

const API_URL = 'http://127.0.0.1:8000'

function StudentAssignments({ courses }) {
  const [selectedCourseId, setSelectedCourseId] = useState('')
  const [assignments, setAssignments] = useState([])
  const [selectedAssignmentId, setSelectedAssignmentId] = useState('')

  const [mySubmission, setMySubmission] = useState(null)
  const [selectedFile, setSelectedFile] = useState(null)

  const [loadingAssignments, setLoadingAssignments] = useState(false)
  const [loadingSubmission, setLoadingSubmission] = useState(false)
  const [uploading, setUploading] = useState(false)

  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const getToken = () => sessionStorage.getItem('access_token')

  const getErrorMessage = (data, fallback) => {
    if (Array.isArray(data?.detail)) {
      return data.detail.map((item) => item.msg).join(', ')
    }

    return data?.detail || fallback
  }

  const selectedAssignment = assignments.find(
    (assignment) =>
      String(assignment.id) === String(selectedAssignmentId)
  )

  // LOAD ASSIGNMENTS FOR SELECTED COURSE
  useEffect(() => {
    if (!selectedCourseId) {
      return
    }

    const controller = new AbortController()

    const fetchAssignments = async () => {
      const token = getToken()

      if (!token) {
        setError('Your session has expired. Please log in again.')
        return
      }

      setLoadingAssignments(true)
      setError('')
      setSuccess('')
      setAssignments([])
      setSelectedAssignmentId('')
      setMySubmission(null)

      try {
        const response = await fetch(
          `${API_URL}/courses/${selectedCourseId}/assignments`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
            },
            signal: controller.signal,
          }
        )

        const data = await response.json()

        if (!response.ok) {
          throw new Error(
            getErrorMessage(data, 'Unable to load assignments.')
          )
        }

        setAssignments(Array.isArray(data) ? data : [])
      } catch (err) {
        if (err.name !== 'AbortError') {
          console.error('Assignment loading error:', err)
          setError(err.message || 'Unable to load assignments.')
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoadingAssignments(false)
        }
      }
    }

    fetchAssignments()

    return () => controller.abort()
  }, [selectedCourseId])

  // LOAD THE STUDENT'S OWN SUBMISSION
  useEffect(() => {
    if (!selectedAssignmentId) {
      return
    }

    const controller = new AbortController()

    const fetchMySubmission = async () => {
      const token = getToken()

      if (!token) {
        setError('Your session has expired. Please log in again.')
        return
      }

      setLoadingSubmission(true)
      setError('')

      try {
        const response = await fetch(
          `${API_URL}/courses/assignments/${selectedAssignmentId}/my-submission`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
            },
            signal: controller.signal,
          }
        )

        if (response.status === 404) {
          setMySubmission(null)
          return
        }

        const data = await response.json()

        if (!response.ok) {
          throw new Error(
            getErrorMessage(data, 'Unable to load your submission.')
          )
        }

        setMySubmission(data)
      } catch (err) {
        if (err.name !== 'AbortError') {
          console.error('Submission loading error:', err)
          setError(err.message || 'Unable to load your submission.')
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoadingSubmission(false)
        }
      }
    }

    fetchMySubmission()

    return () => controller.abort()
  }, [selectedAssignmentId])

  // HANDLE COURSE SELECTION
  const handleCourseChange = (event) => {
    setSelectedCourseId(event.target.value)

    setAssignments([])
    setSelectedAssignmentId('')
    setMySubmission(null)
    setSelectedFile(null)

    setLoadingAssignments(false)
    setLoadingSubmission(false)

    setError('')
    setSuccess('')
  }

  // HANDLE ASSIGNMENT SELECTION
  const handleAssignmentChange = (event) => {
    setSelectedAssignmentId(event.target.value)

    setMySubmission(null)
    setSelectedFile(null)

    setLoadingSubmission(false)

    setError('')
    setSuccess('')
  }

  // SELECT A FILE
  const handleFileChange = (event) => {
    const file = event.target.files?.[0]

    setSelectedFile(null)
    setError('')
    setSuccess('')

    if (!file) return

    const allowedExtensions = [
      'pdf',
      'doc',
      'docx',
      'txt',
      'zip',
    ]

    const extension = file.name.split('.').pop().toLowerCase()

    if (!allowedExtensions.includes(extension)) {
      setError('Only PDF, DOC, DOCX, TXT and ZIP files are allowed.')
      event.target.value = ''
      return
    }

    if (file.size > 10 * 1024 * 1024) {
      setError('File size must not exceed 10 MB.')
      event.target.value = ''
      return
    }

    setSelectedFile(file)
  }

  // SUBMIT OR RESUBMIT ASSIGNMENT
  const handleSubmitAssignment = async (event) => {
    event.preventDefault()

    if (!selectedFile || !selectedAssignmentId) {
      setError('Please select an assignment and a file.')
      return
    }

    const token = getToken()

    if (!token) {
      setError('Your session has expired. Please log in again.')
      return
    }

    setUploading(true)
    setError('')
    setSuccess('')

    try {
      const formData = new FormData()
      formData.append('file', selectedFile)

      const response = await fetch(
        `${API_URL}/courses/assignments/${selectedAssignmentId}/submit`,
        {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${token}`,
          },
          body: formData,
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          getErrorMessage(data, 'Unable to submit assignment.')
        )
      }

      setSuccess('Assignment submitted successfully!')
      setSelectedFile(null)

      const fileInput = document.getElementById(
        'student-assignment-file'
      )

      if (fileInput) {
        fileInput.value = ''
      }

      // REFRESH THE STUDENT'S SUBMISSION
      const submissionResponse = await fetch(
        `${API_URL}/courses/assignments/${selectedAssignmentId}/my-submission`,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      )

      if (submissionResponse.ok) {
        const submissionData = await submissionResponse.json()
        setMySubmission(submissionData)
      }
    } catch (err) {
      console.error('Assignment submission error:', err)
      setError(err.message || 'Unable to submit assignment.')
    } finally {
      setUploading(false)
    }
  }

  // FORMAT DATE
  const formatDate = (value) => {
    if (!value) return 'Not specified'

    const date = new Date(value)

    if (Number.isNaN(date.getTime())) return value

    return date.toLocaleString()
  }

  return (
    <section id="assignments-section" style={{ marginTop: '38px' }}>
      <div className="section-intro">
        <h2>My Assignments</h2>
        <p>View assignments, submit your work and check your results.</p>
      </div>

      {/* COURSE SELECTION */}
      <div className="panel" style={{ padding: '24px' }}>
        <div className="instructor-form-group">
          <label htmlFor="student-assignment-course">
            Select Course
          </label>

          <select
            id="student-assignment-course"
            value={selectedCourseId}
            onChange={handleCourseChange}
          >
            <option value="">Choose an enrolled course</option>

            {courses.map((enrollment) => (
              <option
                key={enrollment.id}
                value={enrollment.course?.id || ''}
              >
                {enrollment.course?.title || 'Untitled Course'}
              </option>
            ))}
          </select>
        </div>

        {!selectedCourseId && (
          <p style={{ color: '#64748b', marginTop: '16px' }}>
            Select a course to view its assignments.
          </p>
        )}

        {loadingAssignments && (
          <p style={{ marginTop: '16px' }}>
            Loading assignments...
          </p>
        )}

        {selectedCourseId &&
          !loadingAssignments &&
          assignments.length === 0 &&
          !error && (
            <div style={{ marginTop: '20px' }}>
              <h3>No assignments available</h3>
              <p style={{ color: '#64748b' }}>
                Your instructor has not added any assignments to this course.
              </p>
            </div>
          )}

        {/* ASSIGNMENT SELECTION */}
        {assignments.length > 0 && (
          <div
            className="instructor-form-group"
            style={{ marginTop: '20px' }}
          >
            <label htmlFor="student-assignment-select">
              Select Assignment
            </label>

            <select
              id="student-assignment-select"
              value={selectedAssignmentId}
              onChange={handleAssignmentChange}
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
      </div>

      {/* MESSAGES */}
      {error && (
        <div className="panel" style={{ marginTop: '20px' }}>
          <p style={{ color: '#dc2626' }}>{error}</p>
        </div>
      )}

      {success && (
        <div className="panel" style={{ marginTop: '20px' }}>
          <p style={{ color: '#15803d' }}>{success}</p>
        </div>
      )}

      {/* ASSIGNMENT DETAILS */}
      {selectedAssignment && (
        <div
          className="panel"
          style={{ padding: '24px', marginTop: '20px' }}
        >
          <h3>{selectedAssignment.title}</h3>

          <p
            style={{
              color: '#64748b',
              lineHeight: '1.7',
              marginTop: '12px',
              whiteSpace: 'pre-wrap',
            }}
          >
            {selectedAssignment.description || 'No description available.'}
          </p>

          <div style={{ marginTop: '18px', lineHeight: '2' }}>
            <p>
              <strong>Maximum Marks:</strong>{' '}
              {selectedAssignment.max_marks}
            </p>

            <p>
              <strong>Due Date:</strong>{' '}
              {formatDate(selectedAssignment.due_date)}
            </p>
          </div>
        </div>
      )}

      {/* CURRENT SUBMISSION */}
      {selectedAssignmentId && (
        <div
          className="panel"
          style={{ padding: '24px', marginTop: '20px' }}
        >
          <h3>My Submission</h3>

          {loadingSubmission && (
            <p style={{ marginTop: '16px' }}>
              Loading submission status...
            </p>
          )}

          {!loadingSubmission && mySubmission && (
            <div style={{ marginTop: '16px', lineHeight: '2' }}>
              <p>
                <strong>Submitted File:</strong>{' '}
                {mySubmission.file_name}
              </p>

              <p>
                <strong>Submitted At:</strong>{' '}
                {formatDate(mySubmission.submitted_at)}
              </p>

              <p>
                <strong>Status:</strong>{' '}
                {mySubmission.reviewed_at ? (
                  <span style={{ color: '#15803d', fontWeight: '600' }}>
                    Reviewed
                  </span>
                ) : (
                  <span style={{ color: '#b45309', fontWeight: '600' }}>
                    Submitted - Awaiting Review
                  </span>
                )}
              </p>

              {mySubmission.marks_obtained !== null &&
                mySubmission.marks_obtained !== undefined && (
                  <p>
                    <strong>Marks:</strong>{' '}
                    {mySubmission.marks_obtained} /{' '}
                    {selectedAssignment?.max_marks}
                  </p>
                )}

              {mySubmission.feedback && (
                <div
                  style={{
                    marginTop: '14px',
                    padding: '14px',
                    background: '#f1f5f9',
                    borderRadius: '10px',
                  }}
                >
                  <strong>Instructor Feedback</strong>

                  <p
                    style={{
                      marginTop: '8px',
                      whiteSpace: 'pre-wrap',
                    }}
                  >
                    {mySubmission.feedback}
                  </p>
                </div>
              )}
            </div>
          )}

          {!loadingSubmission && !mySubmission && (
            <p style={{ color: '#64748b', marginTop: '12px' }}>
              You have not submitted this assignment yet.
            </p>
          )}
        </div>
      )}

      {/* FILE SUBMISSION */}
      {selectedAssignmentId && !loadingSubmission && (
        <div
          className="panel"
          style={{ padding: '24px', marginTop: '20px' }}
        >
          <h3>
            {mySubmission ? 'Resubmit Assignment' : 'Submit Assignment'}
          </h3>

          <p
            style={{
              color: '#64748b',
              marginTop: '10px',
              marginBottom: '18px',
            }}
          >
            Accepted formats: PDF, DOC, DOCX, TXT and ZIP.
            Maximum size: 10 MB.
          </p>

          <form onSubmit={handleSubmitAssignment}>
            <div className="instructor-form-group">
              <label htmlFor="student-assignment-file">
                Choose File
              </label>

              <input
                id="student-assignment-file"
                type="file"
                accept=".pdf,.doc,.docx,.txt,.zip"
                onChange={handleFileChange}
                required
              />
            </div>

            {selectedFile && (
              <p style={{ color: '#475569', marginTop: '12px' }}>
                Selected: {selectedFile.name}
              </p>
            )}

            <button
              type="submit"
              className="instructor-create-btn"
              style={{ marginTop: '18px' }}
              disabled={uploading || !selectedFile}
            >
              {uploading
                ? 'Uploading...'
                : mySubmission
                  ? 'Resubmit Assignment'
                  : 'Submit Assignment'}
            </button>
          </form>
        </div>
      )}
    </section>
  )
}

export default StudentAssignments
