import { BrowserRouter, Link, Route, Routes } from 'react-router-dom'

function HomePage() {
  return (
    <main className="page">
      <p className="eyebrow">ERANDS</p>
      <h1>Your errands, organized.</h1>
      <p>The application workspace is ready for feature development.</p>
      <Link to="/health">Check API connection</Link>
    </main>
  )
}

function NotFoundPage() {
  return (
    <main className="page">
      <h1>Page not found</h1>
      <Link to="/">Return home</Link>
    </main>
  )
}

export function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </BrowserRouter>
  )
}
